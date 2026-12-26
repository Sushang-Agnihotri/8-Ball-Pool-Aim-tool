package io.github.sushangagnihotri.poolaim

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.DashPathEffect
import android.graphics.Paint
import android.graphics.Typeface
import android.view.MotionEvent
import android.view.View
import io.github.sushangagnihotri.poolaim.Ui.dp
import kotlin.math.max
import kotlin.math.min

/** Guide lines the user lines up by hand. It only draws: it has no access to what is underneath. */
class OverlayView(context: Context, private val prefs: Prefs) : View(context) {
    var editing = true
        set(value) {
            field = value
            if (!value) save()
            invalidate()
        }
    var ghost = prefs.store.getBoolean("o_ghost", true)
    var banks = prefs.store.getBoolean("o_banks", true)
    var finder = prefs.store.getBoolean("o_finder", false)
    private var colour = prefs.store.getInt("o_colour", 0)

    private var rect = Area(0.0, 0.0, 1.0, 1.0)
    private var cue = P(0.0, 0.0)
    private var obj = P(0.0, 0.0)
    private var blockers = listOf<P>()
    private var held = -1 // 0 cue, 1 object, 2..5 corners, 6 table, 10+ blockers
    private var last = P(0.0, 0.0)

    private val density = resources.displayMetrics.density
    private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
    }
    private val fill = Paint(Paint.ANTI_ALIAS_FLAG)
    private val label = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE
        textAlign = Paint.Align.CENTER
        typeface = Typeface.DEFAULT_BOLD
        textSize = 13 * density
    }
    private val dash = DashPathEffect(floatArrayOf(10 * density, 7 * density), 0f)

    private val ball get() = rect.width * 0.0125
    private val touch get() = 26.0 * density

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        load()
    }

    /** Positions are saved separately for portrait and landscape. */
    private fun key(name: String) = "o_${if (width >= height) "land" else "port"}_$name"

    private fun load() {
        if (width == 0 || height == 0) return
        val v = prefs.store.getString(key("layout"), null)?.split(',')?.mapNotNull { it.toDoubleOrNull() }.orEmpty()
        if (v.size < 8 || v.size % 2 != 0 || v.any { !it.isFinite() || it < 0 || it > 1 } || v[2] - v[0] < 0.1 || v[3] - v[1] < 0.1) {
            reset()
            return
        }
        val p = v.chunked(2).map { (x, y) -> P(x * width, y * height) }
        rect = Area(p[0].x, p[0].y, p[1].x, p[1].y)
        cue = rect.clamp(p[2])
        obj = rect.clamp(p[3])
        blockers = p.drop(4).map(rect::clamp)
        invalidate()
    }

    fun save() {
        if (width == 0 || height == 0) return
        val points = listOf(P(rect.left, rect.top), P(rect.right, rect.bottom), cue, obj) + blockers
        prefs.store.edit()
            .putString(key("layout"), points.joinToString(",") { "${it.x / width},${it.y / height}" })
            .putBoolean("o_ghost", ghost).putBoolean("o_banks", banks).putBoolean("o_finder", finder)
            .putInt("o_colour", colour).apply()
    }

    fun reset() {
        val w = min(width * 0.72, height * 0.62 * 2)
        val left = (width - w) / 2
        val top = (height - w / 2) / 2
        rect = Area(left, top, left + w, top + w / 2)
        cue = P(rect.left + w * 0.25, top + w * 0.36)
        obj = P(rect.left + w * 0.62, top + w * 0.2)
        blockers = emptyList()
        invalidate()
    }

    fun swap() {
        cue = obj.also { obj = cue }
        invalidate()
    }

    fun addBall() {
        if (blockers.size < 15) blockers = blockers + P((rect.left + rect.right) / 2, (rect.top + rect.bottom) / 2)
        invalidate()
    }

    fun removeBall() {
        blockers = blockers.dropLast(1)
        invalidate()
    }

    fun nextColour() {
        colour = (colour + 1) % COLOURS.size
        invalidate()
    }

    private fun corners() = listOf(P(rect.left, rect.top), P(rect.right, rect.top), P(rect.left, rect.bottom), P(rect.right, rect.bottom))

    @SuppressLint("ClickableViewAccessibility") // free-form dragging has no single "click" to report
    override fun onTouchEvent(e: MotionEvent): Boolean {
        val at = P(e.x.toDouble(), e.y.toDouble())
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                val points = listOf(0 to cue, 1 to obj) + blockers.mapIndexed { i, b -> 10 + i to b } +
                    corners().mapIndexed { i, p -> 2 + i to p }
                val near = points.minBy { Geometry.dist(it.second, at) }
                held = if (Geometry.dist(near.second, at) < touch) near.first else if (rect.contains(at)) 6 else -1
            }
            MotionEvent.ACTION_MOVE -> move(at - last)
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                held = -1
                save()
            }
        }
        last = at
        invalidate()
        return true
    }

    private fun move(d: P) {
        when (held) {
            0 -> cue = rect.clamp(cue + d)
            1 -> obj = rect.clamp(obj + d)
            in 2..5 -> resize(held - 2, d)
            6 -> {
                val dx = d.x.coerceIn(-rect.left, max(-rect.left, width - rect.right))
                val dy = d.y.coerceIn(-rect.top, max(-rect.top, height - rect.bottom))
                val by = P(dx, dy)
                rect = Area(rect.left + dx, rect.top + dy, rect.right + dx, rect.bottom + dy)
                cue += by
                obj += by
                blockers = blockers.map { it + by }
            }
            else -> if (held >= 10) blockers = blockers.mapIndexed { i, b -> if (i == held - 10) rect.clamp(b + d) else b }
        }
    }

    private fun resize(corner: Int, d: P) {
        val minW = width * 0.15
        val minH = height * 0.12
        val old = rect
        var (l, t, r, b) = rect
        if (corner % 2 == 0) l = (l + d.x).coerceIn(0.0, r - minW) else r = (r + d.x).coerceIn(l + minW, width.toDouble())
        if (corner < 2) t = (t + d.y).coerceIn(0.0, b - minH) else b = (b + d.y).coerceIn(t + minH, height.toDouble())
        rect = Area(l, t, r, b)
        fun scale(p: P) = P(l + (p.x - old.left) / old.width * rect.width, t + (p.y - old.top) / old.height * rect.height)
        cue = scale(cue)
        obj = scale(obj)
        blockers = blockers.map(::scale)
    }

    override fun onDraw(c: Canvas) {
        val main = COLOURS[colour]
        if (editing) c.drawColor(0x30000000)
        stroke(Color.WHITE, 2f)
        edged(line) { c.drawRect(rect.left.toFloat(), rect.top.toFloat(), rect.right.toFloat(), rect.bottom.toFloat(), it) }
        stroke(main, 1f)
        val pockets = rect.pockets()
        for (p in pockets) circle(c, p, 9.0 * density, line)

        if (Geometry.dist(cue, obj) > 1) {
            stroke(main, 2.4f)
            segment(c, cue, obj)
            if (banks) {
                val path = Geometry.bankPath(obj, obj - cue, rect.inset(ball), 3)
                path.zipWithNext().forEach { (a, b) -> segment(c, a, b) }
            }
            if (finder) drawFinder(c, pockets)
            if (ghost) drawGhost(c, main, pockets)
        }
        for (b in blockers) {
            fill.color = 0x50FF5046
            circle(c, b, handle, fill)
            stroke(0xFFFF786E.toInt(), 2f)
            circle(c, b, handle, line)
        }
        drawHandle(c, cue, "C")
        drawHandle(c, obj, "8")
        if (editing) {
            fill.color = Color.WHITE
            for (p in corners()) circle(c, p, 8.0 * density, fill)
        }
    }

    private val handle get() = if (editing) 13.0 * density else max(ball, 6.0 * density)

    private fun drawHandle(c: Canvas, p: P, name: String) {
        stroke(Color.WHITE, 2f)
        circle(c, p, handle, line)
        if (editing) c.drawText(name, p.x.toFloat(), p.y.toFloat() + 4.6f * density, label)
    }

    private fun drawGhost(c: Canvas, main: Int, pockets: List<P>) {
        val best = Geometry.bestPocket(cue, obj, rect, ball, obstacles = blockers) ?: return
        val pocket = pockets[best.index]
        val g = Geometry.ghostBall(obj, pocket, ball)
        stroke(main, 2f, dashed = true)
        segment(c, obj, pocket)
        stroke(Color.WHITE, 1.4f)
        circle(c, g, ball, line)
        stroke(main, 2f)
        circle(c, pocket, 14.0 * density, line)
        val after = Geometry.cueAfterContact(g - cue, pocket - obj, 0.0)
        if (after.length > 0.05) {
            stroke(0xB0FFFFFF.toInt(), 1.6f, dashed = true)
            segment(c, g, rect.clamp(g + after.unit() * (rect.width * (0.05 + 0.2 * after.length))))
        }
        val text = "${Math.round(best.angle)}°"
        val x = (obj.x + 30 * density).toFloat()
        val y = (obj.y - 22 * density).toFloat()
        fill.color = 0xD00F1117.toInt()
        c.drawRoundRect(x - 20 * density, y - 14 * density, x + 20 * density, y + 6 * density, 10 * density, 10 * density, fill)
        c.drawText(text, x, y + density, label)
    }

    private fun drawFinder(c: Canvas, pockets: List<P>) {
        for (pocket in pockets) {
            val hit = Geometry.bankToPocket(obj, pocket, rect.inset(ball)).firstOrNull {
                Geometry.cutAngle(cue, obj, it, ball) <= 75 &&
                    !Geometry.pathBlocked(obj, it, blockers, ball) && !Geometry.pathBlocked(it, pocket, blockers, ball)
            } ?: continue
            stroke(Ui.AMBER, 1.6f, dashed = true)
            segment(c, obj, hit)
            segment(c, hit, pocket)
            fill.color = Ui.AMBER
            circle(c, hit, 4.0 * density, fill)
        }
    }

    private fun stroke(color: Int, width: Float, dashed: Boolean = false) {
        line.color = color
        line.strokeWidth = width * density
        line.pathEffect = if (dashed) dash else null
    }

    /** Draws strokes twice, first wider and dark, so the lines stay visible on light screens. */
    private inline fun edged(paint: Paint, draw: (Paint) -> Unit) {
        if (paint === line) {
            val color = line.color
            val width = line.strokeWidth
            line.color = 0x66000000
            line.strokeWidth = width + 1.6f * density
            draw(line)
            line.color = color
            line.strokeWidth = width
        }
        draw(paint)
    }

    private fun segment(c: Canvas, a: P, b: P) =
        edged(line) { c.drawLine(a.x.toFloat(), a.y.toFloat(), b.x.toFloat(), b.y.toFloat(), it) }

    private fun circle(c: Canvas, p: P, r: Double, paint: Paint) =
        edged(paint) { c.drawCircle(p.x.toFloat(), p.y.toFloat(), r.toFloat(), it) }

    private companion object {
        val COLOURS = listOf("#00E5FF", "#39FF14", "#FFFFFF", "#FF40A0", "#FFC107", "#FF5252", "#B388FF").map(Color::parseColor)
    }
}
