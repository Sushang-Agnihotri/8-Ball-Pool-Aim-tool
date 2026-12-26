package io.github.sushangagnihotri.poolaim

import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.PixelFormat
import android.graphics.drawable.Icon
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowManager
import android.view.WindowManager.LayoutParams
import android.widget.Button
import android.widget.GridLayout
import android.widget.ImageView
import android.widget.LinearLayout
import io.github.sushangagnihotri.poolaim.Ui.dp
import kotlin.math.abs

/**
 * Shows two windows: the full-screen guide lines, and a small tool bubble.
 *
 * While locked, the guide window is not touchable, so taps go to the app underneath and this app never sees them.
 */
class OverlayService : Service() {
    private lateinit var windows: WindowManager
    private var guides: OverlayView? = null
    private var tools: LinearLayout? = null
    private lateinit var guideParams: LayoutParams
    private lateinit var toolParams: LayoutParams

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        showNotification()
        if (intent?.action == STOP || !Settings.canDrawOverlays(this) || !Prefs(this).accepted) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (guides == null) open()
        return START_NOT_STICKY
    }

    private fun windowType() =
        @Suppress("DEPRECATION")
        if (Build.VERSION.SDK_INT >= 26) LayoutParams.TYPE_APPLICATION_OVERLAY else LayoutParams.TYPE_PHONE

    private fun open() {
        windows = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val base = LayoutParams.FLAG_NOT_FOCUSABLE or LayoutParams.FLAG_LAYOUT_IN_SCREEN or LayoutParams.FLAG_LAYOUT_NO_LIMITS
        guideParams = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT, windowType(), base, PixelFormat.TRANSLUCENT)
        if (Build.VERSION.SDK_INT >= 28) {
            guideParams.layoutInDisplayCutoutMode = LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
        }
        toolParams = LayoutParams(
            LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT, windowType(), LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = dp(12)
            y = dp(48)
        }
        val view = OverlayView(this, Prefs(this))
        val bar = buildTools(view)
        try {
            windows.addView(view, guideParams)
            guides = view
            windows.addView(bar, toolParams)
            tools = bar
            running = true
        } catch (_: WindowManager.BadTokenException) {
            stopSelf() // permission was taken away in between
        }
    }

    private fun buildTools(view: OverlayView): LinearLayout {
        val grid = GridLayout(this).apply {
            columnCount = 3
            background = Ui.box(0xF01A212B.toInt(), dp(14).toFloat(), 0x44FFFFFF)
            setPadding(dp(6), dp(6), dp(6), dp(6))
        }
        fun tool(label: Int, action: (Button) -> Unit) {
            lateinit var b: Button
            b = Ui.button(this, getString(label)) { action(b) }
            grid.addView(b, GridLayout.LayoutParams().apply {
                width = dp(84)
                setMargins(dp(3), dp(3), dp(3), dp(3))
            })
        }
        fun shown(b: Button, on: Boolean) = b.setTextColor(if (on) Ui.AMBER else Ui.TEXT)
        fun toggle(label: Int, get: () -> Boolean, set: (Boolean) -> Unit) {
            tool(label) { b ->
                set(!get())
                shown(b, get())
                view.invalidate()
                view.save()
            }
            shown(grid.getChildAt(grid.childCount - 1) as Button, get())
        }
        tool(R.string.tool_play) { b ->
            view.editing = !view.editing
            b.setText(if (view.editing) R.string.tool_play else R.string.tool_move)
            applyTouchMode(view)
            if (!view.editing) grid.visibility = View.GONE
        }
        toggle(R.string.tool_ghost, { view.ghost }, { view.ghost = it })
        toggle(R.string.tool_banks, { view.banks }, { view.banks = it })
        toggle(R.string.tool_finder, { view.finder }, { view.finder = it })
        tool(R.string.tool_ball_add) { view.addBall() }
        tool(R.string.tool_ball_remove) { view.removeBall() }
        tool(R.string.tool_swap) { view.swap() }
        tool(R.string.tool_colour) { view.nextColour() }
        tool(R.string.tool_reset) { view.reset() }
        tool(R.string.tool_hide) { grid.visibility = View.GONE }
        tool(R.string.tool_close) { stopSelf() }

        val bubble = ImageView(this).apply {
            setImageResource(R.drawable.ic_launcher)
            contentDescription = getString(R.string.tool_menu)
        }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(bubble, LinearLayout.LayoutParams(dp(52), dp(52)))
            addView(grid, LinearLayout.LayoutParams(-2, -2).apply { topMargin = dp(4) })
        }
        bubble.setOnClickListener { grid.visibility = if (grid.visibility == View.VISIBLE) View.GONE else View.VISIBLE }
        makeDraggable(bubble, root)
        return root
    }

    private fun applyTouchMode(view: OverlayView) {
        if (view.editing) {
            guideParams.flags = guideParams.flags and LayoutParams.FLAG_NOT_TOUCHABLE.inv()
            guideParams.alpha = 1f
        } else {
            guideParams.flags = guideParams.flags or LayoutParams.FLAG_NOT_TOUCHABLE
            // Android 12+ only lets touches through windows that are at most 80% opaque.
            guideParams.alpha = 0.8f
        }
        windows.updateViewLayout(view, guideParams)
    }

    @SuppressLint("ClickableViewAccessibility") // performClick is called below
    private fun makeDraggable(handle: View, window: View) {
        val slop = ViewConfiguration.get(this).scaledTouchSlop
        var downX = 0f
        var downY = 0f
        var startX = 0
        var startY = 0
        var moved = false
        handle.setOnTouchListener { v, e ->
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    downX = e.rawX
                    downY = e.rawY
                    startX = toolParams.x
                    startY = toolParams.y
                    moved = false
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = e.rawX - downX
                    val dy = e.rawY - downY
                    if (moved || abs(dx) > slop || abs(dy) > slop) {
                        moved = true
                        val screen = resources.displayMetrics
                        toolParams.x = (startX + dx.toInt()).coerceIn(0, screen.widthPixels - v.width)
                        toolParams.y = (startY + dy.toInt()).coerceIn(0, screen.heightPixels - v.height)
                        windows.updateViewLayout(window, toolParams)
                    }
                }
                MotionEvent.ACTION_UP -> if (!moved) v.performClick()
            }
            true
        }
    }

    private fun showNotification() {
        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val builder = if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(
                NotificationChannel(CHANNEL, getString(R.string.overlay_channel), NotificationManager.IMPORTANCE_LOW),
            )
            Notification.Builder(this, CHANNEL)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val stop = PendingIntent.getService(
            this, 1, Intent(this, OverlayService::class.java).setAction(STOP), PendingIntent.FLAG_IMMUTABLE,
        )
        val notification = builder
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(getString(R.string.overlay_running))
            .setContentText(getString(R.string.overlay_running_text))
            .setContentIntent(open)
            .setOngoing(true)
            .addAction(Notification.Action.Builder(Icon.createWithResource(this, R.drawable.ic_notification), getString(R.string.stop), stop).build())
            .build()
        if (Build.VERSION.SDK_INT >= 34) startForeground(ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        else startForeground(ID, notification)
    }

    override fun onDestroy() {
        running = false
        guides?.let {
            it.save()
            windows.removeView(it)
        }
        tools?.let { windows.removeView(it) }
        guides = null
        tools = null
        super.onDestroy()
    }

    companion object {
        private const val STOP = "io.github.sushangagnihotri.poolaim.STOP"
        private const val CHANNEL = "overlay"
        private const val ID = 1

        @Volatile
        var running = false
            private set
    }
}
