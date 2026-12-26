package io.github.sushangagnihotri.poolaim

import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** Shot maths. A line-for-line port of `src/pool_aim/geometry.py`; keep the two in step. */
data class P(val x: Double, val y: Double) {
    operator fun plus(o: P) = P(x + o.x, y + o.y)
    operator fun minus(o: P) = P(x - o.x, y - o.y)
    operator fun times(k: Double) = P(x * k, y * k)
    val length get() = hypot(x, y)
    fun unit(): P = if (length < 1e-9) P(0.0, 0.0) else P(x / length, y / length)
    fun dot(o: P) = x * o.x + y * o.y
}

data class Area(val left: Double, val top: Double, val right: Double, val bottom: Double) {
    val width get() = right - left
    val height get() = bottom - top
    fun clamp(p: P) = P(min(max(p.x, left), right), min(max(p.y, top), bottom))
    fun contains(p: P) = p.x in left..right && p.y in top..bottom
    fun inset(margin: Double): Area {
        val m = max(0.0, min(margin, min(width / 2 - 1, height / 2 - 1)))
        return Area(left + m, top + m, right - m, bottom - m)
    }

    fun pockets(): List<P> {
        val mid = (left + right) / 2
        return listOf(P(left, top), P(mid, top), P(right, top), P(left, bottom), P(mid, bottom), P(right, bottom))
    }
}

data class Contact(val index: Int, val ghost: P, val distance: Double)
data class PocketChoice(val index: Int, val angle: Double)

object Geometry {
    fun dist(a: P, b: P) = (b - a).length

    fun ghostBall(obj: P, pocket: P, radius: Double) = obj - (pocket - obj).unit() * (2 * radius)

    fun angleBetween(a: P, b: P): Double {
        if (a.length < 1e-9 || b.length < 1e-9) return 0.0
        return Math.toDegrees(acos((a.dot(b) / (a.length * b.length)).coerceIn(-1.0, 1.0)))
    }

    fun cutAngle(cue: P, obj: P, pocket: P, radius: Double = 0.0) =
        angleBetween(ghostBall(obj, pocket, radius) - cue, pocket - obj)

    fun pathBlocked(a: P, b: P, obstacles: List<P>, radius: Double): Boolean {
        val length = dist(a, b)
        if (length < 1e-9) return false
        val u = (b - a).unit()
        return obstacles.any { o ->
            val r = o - a
            val along = r.dot(u).coerceIn(0.0, length)
            (r - u * along).length < 2 * radius - 1e-6
        }
    }

    fun bestPocket(cue: P, obj: P, rect: Area, radius: Double, maxCut: Double = 80.0, obstacles: List<P> = emptyList()): PocketChoice? {
        var best: PocketChoice? = null
        rect.pockets().forEachIndexed { i, pocket ->
            if (dist(obj, pocket) <= 2 * radius) return@forEachIndexed
            val angle = cutAngle(cue, obj, pocket, radius)
            val current = best
            if (angle > maxCut || (current != null && angle >= current.angle)) return@forEachIndexed
            val ghost = ghostBall(obj, pocket, radius)
            if (pathBlocked(cue, ghost, obstacles, radius) || pathBlocked(obj, pocket, obstacles, radius)) return@forEachIndexed
            best = PocketChoice(i, angle)
        }
        return best
    }

    /** Points of a ray that bounces off the rails of [rect]: the start, then one point per rail hit. */
    fun bankPath(start: P, direction: P, rect: Area, maxBanks: Int): List<P> {
        var v = direction
        var c = start
        val points = mutableListOf(start)
        if (!(v.x.isFinite() && v.y.isFinite()) || (v.x == 0.0 && v.y == 0.0)) return points
        repeat(max(0, maxBanks)) {
            val tx = if (v.x > 0) (rect.right - c.x) / v.x else if (v.x < 0) (rect.left - c.x) / v.x else -1.0
            val ty = if (v.y > 0) (rect.bottom - c.y) / v.y else if (v.y < 0) (rect.top - c.y) / v.y else -1.0
            val okX = tx > 1e-3
            val okY = ty > 1e-3
            if (!okX && !okY) return points
            val useX = okX && (!okY || tx <= ty)
            c += v * (if (useX) tx else ty)
            points += c
            v = if (useX) P(-v.x, v.y) else P(v.x, -v.y)
        }
        return points
    }

    fun firstContact(start: P, direction: P, targets: List<P>, radius: Double): Contact? {
        if (direction.length < 1e-9) return null
        val u = direction.unit()
        var best: Contact? = null
        targets.forEachIndexed { i, t ->
            val r = t - start
            val along = r.dot(u)
            val off2 = r.dot(r) - along * along
            val reach2 = 4 * radius * radius
            if (along <= 0 || off2 >= reach2) return@forEachIndexed
            val d = max(0.0, along - sqrt(reach2 - off2))
            if (d < (best?.distance ?: Double.MAX_VALUE)) best = Contact(i, start + u * d, d)
        }
        return best
    }

    /** Cue ball direction after contact. [follow]: 0 stun (tangent line), 1 rolling, -1 full draw. */
    fun cueAfterContact(aim: P, lineOfCentres: P, follow: Double): P {
        val a = aim.unit()
        val n = lineOfCentres.unit()
        return (a - n * a.dot(n)) * (5.0 / 7) + a * (2.0 / 7 * follow)
    }

    /** Rail points that send [obj] into [pocket] with one bank (mirror-image method), shortest first. */
    fun bankToPocket(obj: P, pocket: P, rect: Area): List<P> {
        val found = mutableListOf<Pair<Double, P>>()
        val margin = 0.03 * rect.width
        for (x in listOf(rect.left, rect.right)) {
            val mirror = P(2 * x - pocket.x, pocket.y)
            val travel = mirror.x - obj.x
            if (abs(pocket.x - x) < 1e-6 || abs(travel) < 1e-9 || abs(obj.x - x) < 1e-6) continue
            val t = (x - obj.x) / travel
            val hit = obj + (mirror - obj) * t
            if (t > 0 && t < 1 && hit.y > rect.top + margin && hit.y < rect.bottom - margin) found += dist(obj, mirror) to hit
        }
        for (y in listOf(rect.top, rect.bottom)) {
            val mirror = P(pocket.x, 2 * y - pocket.y)
            val travel = mirror.y - obj.y
            if (abs(pocket.y - y) < 1e-6 || abs(travel) < 1e-9 || abs(obj.y - y) < 1e-6) continue
            val t = (y - obj.y) / travel
            val hit = obj + (mirror - obj) * t
            if (t > 0 && t < 1 && hit.x > rect.left + margin && hit.x < rect.right - margin) found += dist(obj, mirror) to hit
        }
        return found.sortedBy { it.first }.map { it.second }
    }
}
