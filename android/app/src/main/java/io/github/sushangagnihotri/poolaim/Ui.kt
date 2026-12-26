package io.github.sushangagnihotri.poolaim

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.content.res.ColorStateList
import android.view.Gravity
import android.view.View
import android.view.WindowInsets
import android.widget.Button
import android.widget.CheckBox
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

object Ui {
    val INK = Color.parseColor("#0F1319")
    val CARD = Color.parseColor("#1A212B")
    val TEXT = Color.parseColor("#EEF1F6")
    val SOFT = Color.parseColor("#A7B0BF")
    val AMBER = Color.parseColor("#FFD34D")
    val CHALK = Color.parseColor("#4F9FE0")

    fun Context.dp(v: Number) = (v.toFloat() * resources.displayMetrics.density).toInt()

    fun box(color: Int, radius: Float, stroke: Int = 0) = RippleDrawable(
        ColorStateList.valueOf(0x33FFFFFF),
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = radius
            if (stroke != 0) setStroke(2, stroke)
        },
        null,
    )

    fun text(context: Context, value: CharSequence, size: Float, color: Int, bold: Boolean = false) = TextView(context).apply {
        text = value
        textSize = size
        setTextColor(color)
        if (bold) typeface = android.graphics.Typeface.DEFAULT_BOLD
    }

    fun button(context: Context, label: CharSequence, onClick: () -> Unit) = Button(context).apply {
        text = label
        isAllCaps = false
        textSize = 14f
        setTextColor(TEXT)
        minWidth = 0
        minimumWidth = 0
        minHeight = context.dp(48)
        minimumHeight = context.dp(48)
        stateListAnimator = null
        background = box(CARD, context.dp(10).toFloat(), 0x33FFFFFF)
        setPadding(context.dp(12), 0, context.dp(12), 0)
        setOnClickListener { onClick() }
    }

    /** Keeps content clear of the status bar, navigation bar and camera cut-out. */
    fun padForBars(view: View, extra: Int) = view.setOnApplyWindowInsetsListener { v, insets ->
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            val i = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
            v.setPadding(i.left + extra, i.top + extra, i.right + extra, i.bottom + extra)
        } else {
            @Suppress("DEPRECATION")
            v.setPadding(
                insets.systemWindowInsetLeft + extra, insets.systemWindowInsetTop + extra,
                insets.systemWindowInsetRight + extra, insets.systemWindowInsetBottom + extra,
            )
        }
        insets
    }

    /** First-run notice: both boxes must be ticked. With [mustAccept] false it is shown for reading only. */
    fun showNotice(activity: Activity, mustAccept: Boolean, onAccept: () -> Unit = {}) = with(activity) {
        val pad = dp(20)
        val body = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, dp(12), pad, 0)
            addView(text(context, getString(R.string.notice_text), 14.5f, TEXT).apply { setLineSpacing(0f, 1.12f) })
        }
        val builder = AlertDialog.Builder(this, android.R.style.Theme_Material_Dialog_Alert)
            .setTitle(R.string.notice_title)
            .setView(ScrollView(this).apply { addView(body) })
            .setCancelable(!mustAccept)
        if (!mustAccept) {
            builder.setPositiveButton(R.string.close, null).show()
            return@with
        }
        val boxes = listOf(R.string.notice_fair, R.string.notice_risk).map { id ->
            CheckBox(this).apply {
                setText(id)
                setTextColor(TEXT)
                setPadding(dp(8), dp(10), 0, dp(10))
                body.addView(this)
            }
        }
        val dialog = builder
            .setPositiveButton(R.string.accept) { _, _ -> onAccept() }
            .setNegativeButton(R.string.quit) { _, _ -> finish() }
            .show()
        val ok = dialog.getButton(AlertDialog.BUTTON_POSITIVE)
        ok.isEnabled = false
        boxes.forEach { box -> box.setOnCheckedChangeListener { _, _ -> ok.isEnabled = boxes.all { it.isChecked } } }
    }

    fun card(context: Context, title: String, body: String, accent: Int, onClick: () -> Unit): Pair<View, TextView> {
        val detail = text(context, body, 14f, SOFT).apply { setPadding(0, context.dp(4), 0, 0) }
        val view = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            background = box(CARD, context.dp(14).toFloat())
            isClickable = true
            isFocusable = true
            setOnClickListener { onClick() }
            setPadding(context.dp(16), context.dp(16), context.dp(16), context.dp(16))
            addView(View(context).apply {
                background = GradientDrawable().apply {
                    shape = GradientDrawable.OVAL
                    setColor(accent)
                }
            }, LinearLayout.LayoutParams(context.dp(18), context.dp(18)).apply { marginEnd = context.dp(16) })
            addView(LinearLayout(context).apply {
                orientation = LinearLayout.VERTICAL
                addView(text(context, title, 18f, TEXT, bold = true))
                addView(detail)
            }, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        }
        return view to detail
    }
}
