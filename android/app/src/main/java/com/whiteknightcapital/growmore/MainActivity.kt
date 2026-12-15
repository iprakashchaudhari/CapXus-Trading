package com.whiteknightcapital.growmore

import android.app.Activity
import android.os.Bundle
import android.graphics.Typeface
import android.view.Gravity
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    private fun label(text: String, size: Float, bold: Boolean = false): TextView =
        TextView(this).apply {
            this.text = text
            textSize = size
            setTextColor(0xFF17221B.toInt())
            if (bold) setTypeface(typeface, Typeface.BOLD)
            setPadding(0, 10, 0, 10)
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.TOP
            setPadding(24, 36, 24, 24)
            setBackgroundColor(0xFFF4F7F4.toInt())
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
        }

        root.addView(label("WHITE KNIGHT CAPITAL", 25f, true))
        root.addView(label("GROW MORE", 18f, true))
        root.addView(label("Options Trading Assistant", 15f))
        root.addView(label("PAPER TRADING ONLY", 14f, true).apply {
            setTextColor(0xFF9A5B00.toInt())
        })

        val divider = TextView(this).apply {
            text = "━━━━━━━━━━━━━━━━━━━━━━━━"
            textSize = 14f
            setTextColor(0xFF9AA79D.toInt())
        }
        root.addView(divider)

        root.addView(label("Risk limits", 20f, true))
        root.addView(label("• Maximum capital allocation: 80%"))
        root.addView(label("• Maximum deployment: ₹10,00,000"))
        root.addView(label("• Daily loss lock: 10%"))
        root.addView(label("• Live orders: DISABLED"))

        root.addView(label("Broker: Kotak Neo (not connected)", 15f, true))
        root.addView(label(
            "This initial app screen is a safe project preview. " +
                "No market data is fetched and no orders are placed.",
            14f
        ))

        setContentView(root)
    }
}
