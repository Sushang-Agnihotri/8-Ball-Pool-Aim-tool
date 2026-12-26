package io.github.sushangagnihotri.poolaim

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.DashPathEffect
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RadialGradient
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.Typeface
import android.view.Choreographer
import android.view.MotionEvent
import android.view.View
import io.github.sushangagnihotri.poolaim.Table.Companion.LENGTH
import io.github.sushangagnihotri.poolaim.Table.Companion.RADIUS
import io.github.sushangagnihotri.poolaim.Table.Companion.WIDTH
import io.github.sushangagnihotri.poolaim.Ui.dp
import kotlin.math.PI
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.min
import kotlin.math.sin

/** The offline table: draws it, handles touch, and runs the physics in step with the screen. */
class PracticeView(context: Context) : View(context), Choreographer.FrameCallback {
    var onMessage: (String) -> Unit = {}
    var onShotEnd: (pots: Int, good: Boolean) -> Unit = { _, _ -> }
    var guides = 2
        set(value) {
            field = value
            invalidate()
        }
    var drill = -1
        private set
    var shots = 0
        private set
    var pots = 0
        private set
    var streak = 0
        private set

    private var table = Table(Table.eightBall())
    private var angle = 0.0
    private var power = 0.0
    private var side = 0.0
    private var follow = 0.0
    private var placing = false
    private var scratch = false
    private var shotPots = 0
    private var undo: List<Ball>? = null
    private var running = false
    private var lastFrame = 0L
    private val sfx = Sfx()

    private enum class Grab { NONE, AIM, POWER, SPIN, CUE, FINE }
    private var grab = Grab.NONE
    private var lastTouch = P(0.0, 0.0)

    // View geometry, set in onSizeChanged
    private var unit = 1f
    private val felt = RectF()
    private val powerBar = RectF()
    private val fineBar = RectF()
    private var spin = P(0.0, 0.0)
    private var spinR = 1f

    private val fill = Paint(Paint.ANTI_ALIAS_FLAG)
    private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
    }
    private val label = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        textAlign = Paint.Align.CENTER
        typeface = Typeface.DEFAULT_BOLD
    }
    private var woodShader: Shader? = null
    private var feltShader: Shader? = null
    private var powerShader: Shader? = null
    private val clip = Path()

    fun load(balls: List<Ball>, message: String, drill: Int = -1) {
        if (table.moving) { // a shot is still rolling: play it out so that it counts
            count(table.settle())
            finishShot()
        }
        stopLoop()
        table = Table(balls)
        this.drill = drill
        placing = false
        undo = null
        power = 0.0
        balls.getOrNull(1)?.let { angle = atan2(it.y - table.cue.y, it.x - table.cue.x) }
        onMessage(message)
        invalidate()
    }

    fun undo() {
        val saved = undo ?: return
        if (table.moving) return
        table = Table(saved.map { it.copy() })
        placing = false
        invalidate()
    }

    fun pause() = stopLoop()
    fun resume() {
        if (table.moving) startLoop()
    }

    fun release() {
        stopLoop()
        sfx.release()
    }

    private fun shoot() {
        if (table.moving || power < 0.03) return
        if (!table.isFree(table.cue.x, table.cue.y, 0)) return
        placing = false
        undo = table.snapshot()
        shotPots = 0
        scratch = false
        shots++
        table.strike(angle, power, follow, side)
        startLoop()
    }

    private fun startLoop() {
        if (running) return
        running = true
        lastFrame = 0
        Choreographer.getInstance().postFrameCallback(this)
    }

    private fun stopLoop() {
        running = false
        Choreographer.getInstance().removeFrameCallback(this)
    }

    override fun doFrame(now: Long) {
        if (!running) return
        val seconds = if (lastFrame == 0L) 1 / 60.0 else min((now - lastFrame) / 1e9, 0.05)
        lastFrame = now
        val events = table.advance(seconds)
        Hit.entries.forEach { kind -> events.filter { it.kind == kind }.maxByOrNull { it.speed }?.let(sfx::play) }
        count(events)
        invalidate()
        if (table.moving) Choreographer.getInstance().postFrameCallback(this) else finishShot()
    }

    private fun count(events: List<Event>) {
        for (e in events) if (e.kind == Hit.POCKET) {
            if (e.a == 0) scratch = true else shotPots++
        }
    }

    private fun finishShot() {
        running = false
        val good = shotPots > 0 && !scratch
        pots += shotPots
        streak = if (good) streak + 1 else 0
        val targetDown = table.balls.first { it.number == 1 }.pocketed
        when {
            scratch -> {
                table.respotCue()
                placing = true
                onMessage(context.getString(R.string.place_cue))
            }
            drill >= 0 -> onMessage(context.getString(if (targetDown) R.string.drill_done else R.string.drill_missed))
            table.balls.none { it.number != 0 && !it.pocketed } -> onMessage(context.getString(R.string.cleared))
            else -> onMessage(context.getString(R.string.aim_hint))
        }
        onShotEnd(shotPots, good && (drill < 0 || targetDown))
        invalidate()
    }

    // ---------------- Layout and touch -----------------
    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        val gutter = context.dp(64).toFloat()
        val availW = w - 2 * gutter
        unit = min(availW / (LENGTH + 13).toFloat(), h / (WIDTH + 13.5).toFloat())
        val fw = LENGTH.toFloat() * unit
        val fh = WIDTH.toFloat() * unit
        felt.set((w - fw) / 2, (h - fh) / 2, (w + fw) / 2, (h + fh) / 2)
        val bar = context.dp(26).toFloat()
        val left = (felt.left - 6.5f * unit) / 2
        powerBar.set(left - bar / 2, h * 0.1f, left + bar / 2, h * 0.9f)
        val right = w - left
        spinR = context.dp(28).toFloat()
        spin = P(right.toDouble(), (h * 0.1f + spinR).toDouble())
        fineBar.set(right - bar / 2, h * 0.1f + spinR * 2 + context.dp(20), right + bar / 2, h * 0.9f)
        woodShader = LinearGradient(
            0f, felt.top - 6 * unit, 0f, felt.bottom + 6 * unit,
            intArrayOf(0xFF6B3D1F.toInt(), 0xFF4A2812.toInt(), 0xFF5A3218.toInt()), null, Shader.TileMode.CLAMP,
        )
        feltShader = RadialGradient(
            felt.centerX(), felt.centerY(), fw * 0.62f, 0xFF1A8F74.toInt(), 0xFF0D6552.toInt(), Shader.TileMode.CLAMP,
        )
        powerShader = LinearGradient(
            0f, powerBar.top, 0f, powerBar.bottom,
            intArrayOf(0xFF4CD964.toInt(), 0xFFFFC107.toInt(), 0xFFFF3B30.toInt()), null, Shader.TileMode.CLAMP,
        )
    }

    private fun vx(x: Double) = felt.left + x.toFloat() * unit
    private fun vy(y: Double) = felt.top + y.toFloat() * unit
    private fun toTable(x: Float, y: Float) = P(((x - felt.left) / unit).toDouble(), ((y - felt.top) / unit).toDouble())

    @SuppressLint("ClickableViewAccessibility") // a game surface: there is no single "click" to report
    override fun onTouchEvent(e: MotionEvent): Boolean {
        if (table.moving) return true
        val at = P(e.x.toDouble(), e.y.toDouble())
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                grab = pick(at)
                lastTouch = at
                drag(at, first = true)
            }
            MotionEvent.ACTION_MOVE -> drag(at, first = false)
            MotionEvent.ACTION_UP -> {
                drag(at, first = false)
                if (grab == Grab.POWER) shoot()
                power = 0.0
                grab = Grab.NONE
            }
            MotionEvent.ACTION_CANCEL -> {
                power = 0.0
                grab = Grab.NONE
            }
        }
        lastTouch = at
        invalidate()
        return true
    }

    private fun pick(at: P): Grab {
        val slack = context.dp(16)
        val onTable = toTable(at.x.toFloat(), at.y.toFloat())
        return when {
            at.x < powerBar.right + slack -> Grab.POWER
            (at - spin).length < spinR + slack -> Grab.SPIN
            at.x > fineBar.left - slack -> Grab.FINE
            placing && (onTable - table.cue.pos).length < 5 -> Grab.CUE
            else -> Grab.AIM
        }
    }

    private fun drag(at: P, first: Boolean) {
        val cue = table.cue
        val t = toTable(at.x.toFloat(), at.y.toFloat())
        when (grab) {
            Grab.AIM -> if ((t - cue.pos).length > 2 * RADIUS) angle = atan2(t.y - cue.y, t.x - cue.x)
            Grab.FINE -> if (!first) angle += (at.y - lastTouch.y) / fineBar.height() * PI / 30
            Grab.POWER -> power = ((at.y - powerBar.top) / powerBar.height()).coerceIn(0.0, 1.0)
            Grab.SPIN -> {
                val d = (at - spin) * (1.0 / (spinR * 0.8))
                val size = d.length
                val s = if (size < 0.15) P(0.0, 0.0) else if (size > 1) d.unit() else d
                side = s.x
                follow = -s.y
            }
            Grab.CUE -> {
                val x = t.x.coerceIn(RADIUS, LENGTH - RADIUS)
                val y = t.y.coerceIn(RADIUS, WIDTH - RADIUS)
                if (table.isFree(x, y, 0)) {
                    cue.x = x
                    cue.y = y
                }
            }
            Grab.NONE -> Unit
        }
    }

    // ---------------- Drawing -----------------
    override fun onDraw(c: Canvas) {
        drawTable(c)
        val idle = !table.moving
        if (idle && guides > 0) drawGuides(c)
        for (b in table.balls) if (!b.pocketed) drawBall(c, vx(b.x), vy(b.y), RADIUS.toFloat() * unit, b.number)
        if (idle) drawCue(c)
        if (placing) {
            line.color = Ui.AMBER
            line.strokeWidth = 2f * resources.displayMetrics.density
            c.drawCircle(vx(table.cue.x), vy(table.cue.y), RADIUS.toFloat() * unit * 1.9f, line)
        }
        drawControls(c)
    }

    private fun drawTable(c: Canvas) {
        val u = unit
        fill.shader = woodShader
        c.drawRoundRect(felt.left - 6 * u, felt.top - 6 * u, felt.right + 6 * u, felt.bottom + 6 * u, 4 * u, 4 * u, fill)
        fill.shader = null
        fill.color = 0xFF0B5A49.toInt()
        c.drawRect(felt.left - 2 * u, felt.top - 2 * u, felt.right + 2 * u, felt.bottom + 2 * u, fill)
        fill.shader = feltShader
        c.drawRect(felt, fill)
        fill.shader = null
        line.color = 0x28FFFFFF
        line.strokeWidth = 0.15f * u
        c.drawLine(vx(25.0), felt.top, vx(25.0), felt.bottom, line)
        fill.color = 0xFFE9DCB8.toInt()
        for (i in 1..7) if (i != 4) for (y in doubleArrayOf(-4.2, WIDTH + 4.2)) c.drawCircle(vx(i * 12.5), vy(y), 0.4f * u, fill)
        for (i in 1..3) for (x in doubleArrayOf(-4.2, LENGTH + 4.2)) c.drawCircle(vx(x), vy(i * 12.5), 0.4f * u, fill)
        fill.color = 0xFF050507.toInt()
        Table.POCKETS.forEachIndexed { i, p -> c.drawCircle(vx(p.x), vy(p.y + (if (i < 3) -0.6 else 0.6)), 2.5f * u, fill) }
    }

    private fun drawBall(c: Canvas, x: Float, y: Float, r: Float, number: Int) {
        fill.color = 0x50000000
        c.drawCircle(x + r * 0.22f, y + r * 0.3f, r, fill)
        val base = COLOURS[if (number <= 8) number else number - 8]
        fill.color = if (number > 8) COLOURS[0] else base
        c.drawCircle(x, y, r, fill)
        if (number > 8) {
            clip.rewind()
            clip.addCircle(x, y, r, Path.Direction.CW)
            c.save()
            c.clipPath(clip)
            fill.color = base
            c.drawRect(x - r, y - r * 0.55f, x + r, y + r * 0.55f, fill)
            c.restore()
        }
        if (number > 0) {
            fill.color = COLOURS[0]
            c.drawCircle(x, y, r * 0.5f, fill)
            label.color = 0xFF15151A.toInt()
            label.textSize = r * 0.75f
            c.drawText(number.toString(), x, y + r * 0.27f, label)
        }
        fill.color = 0x70FFFFFF
        c.drawCircle(x - r * 0.38f, y - r * 0.42f, r * 0.2f, fill)
    }

    private fun drawGuides(c: Canvas) {
        val density = resources.displayMetrics.density
        val r = RADIUS.toFloat() * unit
        val cue = table.cue.pos
        val aim = P(cos(angle), sin(angle))
        val others = table.balls.filter { it.number != 0 && !it.pocketed }
        val rails = Area(0.0, 0.0, LENGTH, WIDTH).inset(RADIUS)
        val free = Geometry.bankPath(cue, aim, rails, 2)
        val hit = Geometry.firstContact(cue, aim, others.map { it.pos }, RADIUS)
        line.strokeWidth = 1.6f * density
        if (hit == null || (free.size > 1 && Geometry.dist(free[0], free[1]) < hit.distance)) {
            for (i in 0 until min(guides, free.size - 1)) segment(c, free[i], free[i + 1], Color.WHITE, dashed = i > 0)
            return
        }
        val target = others[hit.index].pos
        val centres = target - hit.ghost
        segment(c, cue, hit.ghost, Color.WHITE)
        line.color = Color.WHITE
        c.drawCircle(vx(hit.ghost.x), vy(hit.ghost.y), r, line)
        if (guides == 1) {
            segment(c, target, target + centres.unit() * 8.0, Color.WHITE)
            return
        }
        val path = Geometry.bankPath(target, centres, rails, 2)
        for (i in 0 until path.size - 1) {
            val drop = Table.pocketOnPath(path[i], path[i + 1])
            segment(c, path[i], drop ?: path[i + 1], Ui.AMBER, dashed = i > 0)
            if (drop != null) break
        }
        val after = Geometry.cueAfterContact(aim, centres, follow)
        if (after.length > 0.05) {
            segment(c, hit.ghost, rails.clamp(hit.ghost + after.unit() * (6 + 16 * after.length)), 0xB0FFFFFF.toInt(), dashed = true)
        }
    }

    private val dash = DashPathEffect(floatArrayOf(14f, 12f), 0f)
    private fun segment(c: Canvas, a: P, b: P, color: Int, dashed: Boolean = false) {
        line.color = color
        line.pathEffect = if (dashed) dash else null
        c.drawLine(vx(a.x), vy(a.y), vx(b.x), vy(b.y), line)
        line.pathEffect = null
    }

    private fun drawCue(c: Canvas) {
        val r = RADIUS.toFloat() * unit
        val dx = cos(angle).toFloat()
        val dy = sin(angle).toFloat()
        val gap = r * (1.5f + 8 * power.toFloat())
        val x = vx(table.cue.x) - dx * gap
        val y = vy(table.cue.y) - dy * gap
        line.color = 0xFF2B1609.toInt()
        line.strokeWidth = r * 0.62f
        c.drawLine(x, y, x - dx * r * 34, y - dy * r * 34, line)
        line.color = 0xFFD9A766.toInt()
        line.strokeWidth = r * 0.42f
        c.drawLine(x, y, x - dx * r * 34, y - dy * r * 34, line)
        line.color = Ui.CHALK
        c.drawLine(x, y, x - dx * r * 0.3f, y - dy * r * 0.3f, line)
    }

    private fun drawControls(c: Canvas) {
        val round = powerBar.width() / 2
        fill.color = 0x26FFFFFF
        c.drawRoundRect(powerBar, round, round, fill)
        c.drawRoundRect(fineBar, round, round, fill)
        val end = powerBar.top + powerBar.height() * power.toFloat()
        if (power > 0) {
            fill.shader = powerShader
            c.drawRoundRect(powerBar.left, powerBar.top, powerBar.right, maxOf(end, powerBar.top + 2 * round), round, round, fill)
            fill.shader = null
        }
        // a little cue that is pulled down
        line.color = 0xFFD9A766.toInt()
        line.strokeWidth = round * 0.5f
        c.drawLine(powerBar.centerX(), min(end + round, powerBar.bottom - round), powerBar.centerX(), powerBar.bottom - round * 0.6f, line)
        line.color = Ui.CHALK
        val tip = min(end + round, powerBar.bottom - round)
        c.drawLine(powerBar.centerX(), tip, powerBar.centerX(), tip + round * 0.3f, line)

        line.color = 0x66FFFFFF
        line.strokeWidth = resources.displayMetrics.density
        val offset = ((angle * 30 / PI) % 0.1).toFloat()
        for (i in 0..10) {
            val f = i / 10f + offset
            if (f in 0.03f..0.97f) {
                val y = fineBar.top + fineBar.height() * f
                c.drawLine(fineBar.left + 8, y, fineBar.right - 8, y, line)
            }
        }
        fill.color = COLOURS[0]
        c.drawCircle(spin.x.toFloat(), spin.y.toFloat(), spinR, fill)
        fill.color = 0xFFD0302C.toInt()
        c.drawCircle((spin.x + side * spinR * 0.8).toFloat(), (spin.y - follow * spinR * 0.8).toFloat(), spinR * 0.17f, fill)
    }

    private companion object {
        val COLOURS = listOf("#F6F3E8", "#F2B90F", "#1C4FB8", "#CF2A27", "#5B2A86", "#E8701A", "#12724A", "#7C1D22", "#17171B")
            .map(Color::parseColor)
    }
}
