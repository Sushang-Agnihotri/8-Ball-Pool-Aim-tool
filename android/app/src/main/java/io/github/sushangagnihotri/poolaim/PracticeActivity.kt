package io.github.sushangagnihotri.poolaim

import android.app.Activity
import android.os.Build
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import io.github.sushangagnihotri.poolaim.Ui.dp

class PracticeActivity : Activity() {
    private lateinit var view: PracticeView
    private lateinit var title: TextView
    private lateinit var score: TextView
    private lateinit var guides: Button
    private lateinit var prefs: Prefs

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        prefs = Prefs(this)
        if (!prefs.accepted) {
            finish()
            return
        }
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        if (Build.VERSION.SDK_INT >= 28) {
            window.attributes.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
        }
        title = Ui.text(this, getString(R.string.aim_hint), 13f, Ui.AMBER)
        score = Ui.text(this, "", 12f, Ui.SOFT)
        view = PracticeView(this)
        view.contentDescription = getString(R.string.practice_table_description)
        view.onMessage = { title.text = it }
        view.onShotEnd = { pots, good ->
            prefs.addShot(pots, view.streak)
            if (good && view.drill >= 0) prefs.drillDone(view.drill)
            showScore()
        }
        guides = Ui.button(this, "") {
            view.guides = (view.guides + 1) % 3
            showGuides()
        }
        val bar = LinearLayout(this).apply {
            gravity = Gravity.CENTER_VERTICAL
            addView(LinearLayout(context).apply {
                orientation = LinearLayout.VERTICAL
                addView(title)
                addView(score)
            }, LinearLayout.LayoutParams(0, -2, 1f))
            listOf(
                Ui.button(context, getString(R.string.layout_eight)) { view.load(Table.eightBall(), getString(R.string.aim_hint)) },
                Ui.button(context, getString(R.string.layout_nine)) { view.load(Table.nineBall(), getString(R.string.aim_hint)) },
                Ui.button(context, getString(R.string.layout_random)) { view.load(Table.scatter(), getString(R.string.aim_hint)) },
                Ui.button(context, getString(R.string.layout_drill)) { loadDrill((view.drill + 1) % Table.DRILLS) },
                guides,
                Ui.button(context, getString(R.string.undo)) { view.undo() },
            ).forEach { addView(it, LinearLayout.LayoutParams(-2, -2).apply { marginStart = dp(6) }) }
        }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Ui.INK)
            Ui.padForBars(this, dp(8))
            addView(bar)
            addView(view, LinearLayout.LayoutParams(-1, 0, 1f))
        }
        setContentView(root)
        hideBars()
        view.guides = savedInstanceState?.getInt("guides") ?: 2
        showGuides()
        showScore()
        val drill = savedInstanceState?.getInt("drill") ?: intent.getIntExtra(DRILL, -1)
        if (drill >= 0) loadDrill(drill) else view.load(Table.eightBall(), getString(R.string.aim_hint))
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        if (::view.isInitialized) {
            outState.putInt("guides", view.guides)
            outState.putInt("drill", view.drill)
        }
    }

    private fun loadDrill(index: Int) {
        val hint = resources.getStringArray(R.array.drills)[index]
        view.load(Table.drill(index), getString(R.string.drill_line, index + 1, Table.DRILLS, hint), index)
    }

    private fun showGuides() =
        guides.setText(intArrayOf(R.string.guides_off, R.string.guides_short, R.string.guides_full)[view.guides])

    private fun showScore() {
        score.text = getString(R.string.score_line, view.shots, view.pots, view.streak)
    }

    private fun hideBars() {
        if (Build.VERSION.SDK_INT >= 30) {
            window.setDecorFitsSystemWindows(false)
            window.insetsController?.apply {
                hide(WindowInsets.Type.systemBars())
                systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            }
        } else {
            @Suppress("DEPRECATION")
            window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or View.SYSTEM_UI_FLAG_FULLSCREEN or
                View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_LAYOUT_STABLE
        }
    }

    override fun onPause() {
        super.onPause()
        if (::view.isInitialized) view.pause()
    }

    override fun onResume() {
        super.onResume()
        if (::view.isInitialized) view.resume()
    }

    override fun onDestroy() {
        if (::view.isInitialized) view.release()
        super.onDestroy()
    }

    companion object {
        const val DRILL = "drill"
    }
}
