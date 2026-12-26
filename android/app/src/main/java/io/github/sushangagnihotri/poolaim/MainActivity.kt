package io.github.sushangagnihotri.poolaim

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import io.github.sushangagnihotri.poolaim.Ui.dp

class MainActivity : Activity() {
    private lateinit var prefs: Prefs
    private lateinit var stats: TextView
    private lateinit var drills: TextView
    private lateinit var overlayTitle: TextView
    private var startAfterPermission = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        prefs = Prefs(this)
        startAfterPermission = savedInstanceState?.getBoolean(WAITING) ?: false
        setContentView(buildView())
        if (!prefs.accepted) Ui.showNotice(this, mustAccept = true) { prefs.accept() }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putBoolean(WAITING, startAfterPermission)
    }

    private fun buildView(): View {
        val column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(Ui.text(context, getString(R.string.app_name), 34f, Ui.TEXT, bold = true))
            addView(Ui.text(context, getString(R.string.tagline), 16f, Ui.SOFT))
        }
        fun add(title: Int, body: String, accent: Int, onClick: () -> Unit): Pair<View, TextView> {
            val made = Ui.card(this, getString(title), body, accent, onClick)
            column.addView(made.first, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(12) })
            return made
        }
        add(R.string.practice_title, getString(R.string.practice_body), Ui.AMBER) { practice(-1) }
        drills = add(R.string.drills_title, "", 0xFF1C4FB8.toInt()) {
            val next = (0 until Table.DRILLS).firstOrNull { it.toString() !in prefs.drillsDone } ?: 0
            practice(next)
        }.second
        val overlay = add(R.string.overlay_title, getString(R.string.overlay_body), 0xFFCF2A27.toInt()) { toggleOverlay() }.first
        overlayTitle = ((overlay as LinearLayout).getChildAt(1) as LinearLayout).getChildAt(0) as TextView
        add(R.string.about_title, getString(R.string.about_body), 0xFF12724A.toInt()) { Ui.showNotice(this, mustAccept = false) }
        stats = Ui.text(this, "", 14f, Ui.TEXT)
        column.addView(stats, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(20) })
        column.addView(
            Ui.text(this, getString(R.string.disclaimer_line, BuildConfig.VERSION_NAME), 12f, Ui.SOFT),
            LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(8) },
        )
        return ScrollView(this).apply {
            setBackgroundColor(Ui.INK)
            clipToPadding = false
            Ui.padForBars(this, dp(20))
            addView(column)
        }
    }

    override fun onResume() {
        super.onResume()
        stats.text = getString(R.string.stats, prefs.shots, prefs.potted, prefs.best)
        drills.text = getString(R.string.drills_body, Table.DRILLS, prefs.drillsDone.size)
        if (startAfterPermission) {
            startAfterPermission = false
            if (Settings.canDrawOverlays(this)) startOverlay()
        }
        refreshOverlayTitle()
    }

    private fun refreshOverlayTitle() =
        overlayTitle.setText(if (OverlayService.running) R.string.overlay_stop else R.string.overlay_title)

    private fun practice(drill: Int) {
        if (prefs.accepted) startActivity(Intent(this, PracticeActivity::class.java).putExtra(PracticeActivity.DRILL, drill))
    }

    private fun toggleOverlay() {
        if (!prefs.accepted) return
        if (OverlayService.running) {
            stopService(Intent(this, OverlayService::class.java))
            overlayTitle.setText(R.string.overlay_title)
            return
        }
        dialog(R.string.overlay_ask_title, R.string.overlay_ask_text, R.string.overlay_ask_ok) {
            if (Settings.canDrawOverlays(this)) startOverlay()
            else dialog(R.string.permission_title, R.string.permission_text, R.string.permission_ok) {
                startAfterPermission = true
                try {
                    startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
                } catch (_: ActivityNotFoundException) { // some low-memory phones do not support overlays
                    startAfterPermission = false
                    Toast.makeText(this, R.string.overlay_unsupported, Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun dialog(title: Int, text: Int, ok: Int, onOk: () -> Unit) {
        AlertDialog.Builder(this, android.R.style.Theme_Material_Dialog_Alert)
            .setTitle(title).setMessage(text)
            .setPositiveButton(ok) { _, _ -> onOk() }
            .setNegativeButton(R.string.cancel, null).show()
    }

    private fun startOverlay() {
        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            // Optional: without it the overlay still works and its own Close button stops it.
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        val intent = Intent(this, OverlayService::class.java)
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent) else startService(intent)
        overlayTitle.setText(R.string.overlay_stop)
    }

    private companion object {
        const val WAITING = "waiting_for_permission"
    }
}
