package io.github.sushangagnihotri.poolaim

import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.random.Random

/** Pool physics in inches and seconds. A port of `src/pool_aim/physics.py`; `ParityTest` keeps them equal. */
data class Ball(
    val number: Int,
    var x: Double,
    var y: Double,
    var vx: Double = 0.0,
    var vy: Double = 0.0,
    var sx: Double = 0.0,
    var sy: Double = 0.0,
    var w: Double = 0.0,
    var pocketed: Boolean = false,
) {
    val moving get() = !pocketed && (vx != 0.0 || vy != 0.0 || sx != 0.0 || sy != 0.0)
    val pos get() = P(x, y)
    fun stop() {
        vx = 0.0; vy = 0.0; sx = 0.0; sy = 0.0; w = 0.0
    }
}

enum class Hit { BALL, RAIL, POCKET }
data class Event(val kind: Hit, val a: Int, val b: Int, val speed: Double)

class Table(var balls: List<Ball>) {
    val cue get() = balls.first { it.number == 0 }
    val moving get() = balls.any { it.moving }

    fun snapshot() = balls.map { it.copy() }

    /** [power] 0..1, [follow] -1 (draw)..1 (follow), [side] -1 (left)..1 (right). */
    fun strike(angle: Double, power: Double, follow: Double = 0.0, side: Double = 0.0) {
        val c = cue
        if (c.pocketed) return
        val speed = MAX_SPEED * power.coerceIn(0.0, 1.0)
        val dx = cos(angle)
        val dy = sin(angle)
        c.vx = dx * speed
        c.vy = dy * speed
        val roll = follow.coerceIn(-1.0, 1.0) * speed * 1.1
        c.sx = dx * roll
        c.sy = dy * roll
        c.w = side.coerceIn(-1.0, 1.0) * speed * 0.6
    }

    fun step(dt: Double = DT, events: MutableList<Event>) {
        val active = balls.filter { !it.pocketed }
        for (b in active) if (b.moving) {
            friction(b, dt)
            b.x += b.vx * dt
            b.y += b.vy * dt
        }
        for (i in active.indices) for (j in i + 1 until active.size) {
            val a = active[i]
            val b = active[j]
            if ((a.vx != 0.0 || a.vy != 0.0 || b.vx != 0.0 || b.vy != 0.0) &&
                abs(a.x - b.x) < 2 * RADIUS && abs(a.y - b.y) < 2 * RADIUS
            ) {
                val speed = collide(a, b)
                if (speed > 0) events += Event(Hit.BALL, a.number, b.number, speed)
            }
        }
        for (b in active) {
            if (b.vx == 0.0 && b.vy == 0.0) continue
            val pocket = pocketAt(b.x, b.y)
            if (pocket >= 0) {
                events += Event(Hit.POCKET, b.number, pocket, hypot(b.vx, b.vy))
                b.pocketed = true
                b.stop()
                continue
            }
            val speed = cushion(b)
            if (speed > 0) events += Event(Hit.RAIL, b.number, -1, speed)
        }
    }

    fun advance(seconds: Double): List<Event> {
        val events = mutableListOf<Event>()
        repeat(max(1, Math.round(seconds / DT).toInt())) { step(DT, events) }
        return events
    }

    fun settle(limit: Double = 30.0): List<Event> {
        val events = mutableListOf<Event>()
        var n = (limit / DT).toInt()
        while (n-- > 0 && moving) step(DT, events)
        return events
    }

    fun isFree(x: Double, y: Double, ignore: Int = -1): Boolean {
        if (x < RADIUS || x > LENGTH - RADIUS || y < RADIUS || y > WIDTH - RADIUS || pocketAt(x, y) >= 0) return false
        return balls.all { it.pocketed || it.number == ignore || hypot(it.x - x, it.y - y) >= 2 * RADIUS + 0.01 }
    }

    fun respotCue() {
        val c = cue
        for (i in 0 until 200) {
            val x = LENGTH / 4 + (i / 20) * 1.5
            val y = WIDTH / 2 + (i % 20) * 1.1 * (if (i % 2 == 1) -1 else 1)
            if (isFree(x, y, 0)) {
                c.x = x
                c.y = y
                break
            }
        }
        c.pocketed = false
        c.stop()
    }

    companion object {
        const val LENGTH = 100.0
        const val WIDTH = 50.0
        const val RADIUS = 1.125
        const val MAX_SPEED = 260.0
        const val DT = 1.0 / 480
        private const val GRAVITY = 386.1
        private const val MU_SLIDE = 0.20
        private const val MU_ROLL = 0.012
        private const val BALL_RESTITUTION = 0.95
        private const val RAIL_RESTITUTION = 0.78
        private const val CORNER_CAPTURE = 2.7
        private const val SIDE_CAPTURE = 2.35
        private const val SIDE_OFFSET = 0.6
        const val DRILLS = 8

        val POCKETS = listOf(
            P(0.0, 0.0), P(LENGTH / 2, -SIDE_OFFSET), P(LENGTH, 0.0),
            P(0.0, WIDTH), P(LENGTH / 2, WIDTH + SIDE_OFFSET), P(LENGTH, WIDTH),
        )

        fun pocketAt(x: Double, y: Double): Int = POCKETS.indices.firstOrNull { i ->
            hypot(x - POCKETS[i].x, y - POCKETS[i].y) < (if (i == 1 || i == 4) SIDE_CAPTURE else CORNER_CAPTURE)
        } ?: -1

        /** The point where a ball rolling from [a] to [b] drops into a pocket, or null. */
        fun pocketOnPath(a: P, b: P): P? {
            val steps = max(1, ((b - a).length * 4).toInt())
            return (0..steps).map { a + (b - a) * (it.toDouble() / steps) }.firstOrNull { pocketAt(it.x, it.y) >= 0 }
        }

        private fun friction(b: Ball, dt: Double) {
            val slipX = b.vx - b.sx
            val slipY = b.vy - b.sy
            val slip = hypot(slipX, slipY)
            val grip = MU_SLIDE * GRAVITY * dt
            if (slip > 3.5 * grip) {
                val ux = slipX / slip
                val uy = slipY / slip
                b.vx -= ux * grip
                b.vy -= uy * grip
                b.sx += ux * grip * 2.5
                b.sy += uy * grip * 2.5
            } else {
                b.vx = (5 * b.vx + 2 * b.sx) / 7
                b.vy = (5 * b.vy + 2 * b.sy) / 7
                val speed = hypot(b.vx, b.vy)
                val loss = MU_ROLL * GRAVITY * dt
                val k = if (speed <= loss) 0.0 else (speed - loss) / speed
                b.vx *= k
                b.vy *= k
                b.sx = b.vx
                b.sy = b.vy
            }
            b.w *= max(0.0, 1 - 0.5 * dt)
        }

        private fun collide(a: Ball, b: Ball): Double {
            var dx = b.x - a.x
            var dy = b.y - a.y
            var d = hypot(dx, dy)
            if (d >= 2 * RADIUS) return 0.0
            if (d < 1e-9) {
                dx = 1.0; dy = 0.0; d = 1.0
            }
            val nx = dx / d
            val ny = dy / d
            val push = (2 * RADIUS - d) / 2
            a.x -= nx * push
            a.y -= ny * push
            b.x += nx * push
            b.y += ny * push
            val closing = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
            if (closing <= 0) return 0.0
            val j = closing * (1 + BALL_RESTITUTION) / 2
            a.vx -= j * nx
            a.vy -= j * ny
            b.vx += j * nx
            b.vy += j * ny
            return closing
        }

        private fun cushion(b: Ball): Double {
            var hit = 0.0
            if ((b.x < RADIUS && b.vx < 0) || (b.x > LENGTH - RADIUS && b.vx > 0)) {
                hit = abs(b.vx)
                val inward = if (b.vx < 0) 1 else -1
                b.vx *= -RAIL_RESTITUTION
                b.sx = b.vx * 0.5
                b.vy -= inward * b.w * 0.25
                b.w *= 0.6
            }
            if ((b.y < RADIUS && b.vy < 0) || (b.y > WIDTH - RADIUS && b.vy > 0)) {
                hit = max(hit, abs(b.vy))
                val inward = if (b.vy < 0) 1 else -1
                b.vy *= -RAIL_RESTITUTION
                b.sy = b.vy * 0.5
                b.vx += inward * b.w * 0.25
                b.w *= 0.6
            }
            b.x = min(max(b.x, RADIUS), LENGTH - RADIUS)
            b.y = min(max(b.y, RADIUS), WIDTH - RADIUS)
            return hit
        }

        private fun rack(numbers: List<Int>, rows: List<Int>): List<Ball> {
            val balls = mutableListOf(Ball(0, LENGTH / 4, WIDTH / 2))
            val gap = 2 * RADIUS + 0.02
            var i = 0
            rows.forEachIndexed { r, count ->
                for (k in 0 until count) {
                    balls += Ball(numbers[i++], LENGTH * 0.75 + r * gap * sqrt(3.0) / 2, WIDTH / 2 + (k - (count - 1) / 2.0) * gap)
                }
            }
            return balls
        }

        fun eightBall() = rack(listOf(1, 9, 2, 10, 8, 3, 11, 7, 14, 4, 5, 13, 15, 6, 12), listOf(1, 2, 3, 4, 5))
        fun nineBall() = rack(listOf(1, 2, 3, 4, 9, 5, 6, 7, 8), listOf(1, 2, 3, 2, 1))

        fun scatter(count: Int = 7, random: Random = Random.Default): List<Ball> {
            val balls = mutableListOf(Ball(0, LENGTH / 4, WIDTH / 2))
            var tries = 0
            while (balls.size <= min(count, 15) && tries++ < 5000) {
                val x = random.nextDouble(4.0, LENGTH - 4)
                val y = random.nextDouble(4.0, WIDTH - 4)
                if (balls.all { hypot(it.x - x, it.y - y) > 4 }) balls += Ball(balls.size, x, y)
            }
            return balls
        }

        private fun layout(vararg v: Double) =
            v.toList().chunked(2).mapIndexed { i, (x, y) -> Ball(i, x, y) }

        /** Cue ball first, then the 1 (the ball to pot), then any balls in the way. */
        fun drill(index: Int): List<Ball> = when (index.mod(DRILLS)) {
            0 -> layout(50.0, 25.0, 75.0, 37.5)
            1 -> layout(42.0, 34.5, 72.0, 35.0)
            2 -> layout(80.5, 19.0, 84.0, 42.0)
            3 -> layout(14.0, 9.0, 78.0, 39.0)
            4 -> layout(58.0, 30.0, 78.0, 40.0)
            5 -> layout(40.0, 34.0, 47.0, 14.0)
            6 -> layout(39.0, 43.0, 40.0, 30.0, 49.0, 3.0)
            else -> layout(30.0, 25.0, 62.0, 28.0, 80.0, 34.0, 57.0, 38.0, 79.0, 15.5)
        }
    }
}
