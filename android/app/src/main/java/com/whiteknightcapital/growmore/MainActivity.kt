package com.whiteknightcapital.growmore

import android.app.Activity
import android.os.Bundle
import android.graphics.Typeface
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.text.NumberFormat
import java.util.Locale

class MainActivity : Activity() {
    private val ink = 0xFF17221B.toInt()
    private val green = 0xFF176B3A.toInt()
    private val formatter = NumberFormat.getCurrencyInstance(Locale("en", "IN"))

    private fun text(value: String, size: Float = 15f, bold: Boolean = false): TextView =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(ink)
            if (bold) setTypeface(typeface, Typeface.BOLD)
            setPadding(0, 9, 0, 9)
        }

    private fun section(title: String): TextView =
        text(title, 19f, true).apply { setPadding(0, 20, 0, 8) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(22, 28, 22, 30)
            setBackgroundColor(0xFFF4F7F4.toInt())
        }
        content.addView(text("WHITE KNIGHT CAPITAL", 25f, true))
        content.addView(text("GROW MORE  •  OPTIONS ASSISTANT", 15f, true).apply {
            setTextColor(green)
        })
        content.addView(text("PAPER TRADING ONLY", 14f, true).apply {
            setTextColor(0xFF9A5B00.toInt())
        })

        content.addView(section("Capital settings"))
        content.addView(text("Enter total account capital (₹)"))
        val capitalInput = EditText(this).apply {
            hint = "Example: 500000"
            inputType = 8194
            setSingleLine(true)
            textSize = 18f
        }
        content.addView(capitalInput)

        val capitalResult = text("Enter capital to calculate risk limits.", 16f, true)
        val calculate = Button(this).apply {
            this.text = "CALCULATE CAPITAL & RISK"
            setOnClickListener {
                val capital = capitalInput.text.toString().trim().toDoubleOrNull()
                if (capital == null || capital <= 0.0) {
                    capitalResult.text = "Enter a valid capital amount greater than zero."
                } else {
                    val allowed = minOf(capital * 0.80, 1_000_000.0)
                    val dailyLimit = allowed * 0.10
                    capitalResult.text =
                        "Allowed trading fund (80%): " + formatter.format(allowed) +
                        "\nDaily loss lock (10% of trading fund): " + formatter.format(dailyLimit) +
                        "\nUnused reserve: " + formatter.format(capital - allowed) +
                        "\nPer-trade 3% SL budget: based on actual trade deployment." +
                        "\nPer-trade 5% hard loss cap: based on actual trade deployment."
                }
            }
        }
        content.addView(calculate)
        content.addView(capitalResult)

        content.addView(section("Risk controls"))
        content.addView(text("• Trading allocation: maximum 80% of account"))
        content.addView(text("• Absolute trading-fund cap: ₹10,00,000"))
        content.addView(text("• Per-trade SL budget: 3% of deployed trade capital"))
        content.addView(text("• Per-trade hard loss cap: 5% of deployed trade capital"))
        content.addView(text("• Daily loss lock: 10% of permitted trading fund"))
        content.addView(text("• Live orders: DISABLED"))

        content.addView(section("CALL / PUT scanner"))
        content.addView(text("Scanner status: NOT CONNECTED", 15f, true).apply {
            setTextColor(0xFF9A5B00.toInt())
        })
        content.addView(text(
            "Kotak Neo market data is not connected yet. No live CALL/PUT recommendation " +
                "or entry signal will be displayed until reliable market data and strategy rules are verified."
        ))

        content.addView(section("GROW MORE • SMC + ICT"))
        content.addView(text("Planned analysis: market structure, BOS / CHOCH, liquidity sweep, " +
            "order block, fair value gap, premium / discount and risk-reward."))
        content.addView(text("Strategy engine: development stage — no automated signal enabled."))

        content.addView(section("Paper trading"))
        content.addView(text("Paper mode only. Broker orders and live trading are disabled."))
        content.addView(text("Kotak Neo: NOT CONNECTED"))

        val scroll = ScrollView(this).apply {
            addView(content, ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ))
        }
        setContentView(scroll)
    }
}
