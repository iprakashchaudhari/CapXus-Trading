package com.whiteknightcapital.growmore

import android.app.Activity
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONObject
import java.text.NumberFormat
import java.util.Locale

class MainActivity : Activity() {
    private val ink = 0xFF17251F.toInt()
    private val muted = 0xFF718078.toInt()
    private val green = 0xFF176B45.toInt()
    private val dark = 0xFF10251D.toInt()
    private val canvas = 0xFFF2F5F2.toInt()
    private val formatter = NumberFormat.getCurrencyInstance(Locale("en", "IN"))
    private lateinit var reportResult: TextView
    private lateinit var paperResult: TextView
    private lateinit var capitalValue: TextView
    private lateinit var openValue: TextView
    private lateinit var pnlValue: TextView
    private lateinit var lockValue: TextView

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    private fun txt(value: String, size: Float = 14f, color: Int = ink, bold: Boolean = false) =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) setTypeface(typeface, Typeface.BOLD)
            setPadding(0, dp(3), 0, dp(3))
        }

    private fun card(parent: LinearLayout): LinearLayout {
        val view = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(15), dp(16), dp(15))
            background = GradientDrawable().apply {
                setColor(0xFFFFFFFF.toInt())
                cornerRadius = dp(17).toFloat()
                setStroke(dp(1), 0xFFE4EAE5.toInt())
            }
            elevation = dp(2).toFloat()
        }
        parent.addView(view, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(13) })
        return view
    }

    private fun title(parent: LinearLayout, main: String, sub: String) {
        parent.addView(txt(main, 17f, ink, true))
        parent.addView(txt(sub, 11f, muted))
    }

    private fun button(caption: String, action: () -> Unit) = Button(this).apply {
        text = caption
        textSize = 13f
        isAllCaps = false
        setTextColor(0xFFFFFFFF.toInt())
        backgroundTintList = ColorStateList.valueOf(green)
        setOnClickListener { action() }
    }

    private fun metric(parent: LinearLayout, caption: String, value: String, color: Int = ink): TextView {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(11), dp(10), dp(8), dp(10))
            background = GradientDrawable().apply {
                setColor(0xFFF3F7F3.toInt())
                cornerRadius = dp(13).toFloat()
            }
        }
        box.addView(txt(caption, 10f, muted, true))
        val number = txt(value, 17f, color, true)
        box.addView(number)
        parent.addView(box, LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(7) })
        return number
    }

    private fun chooseJson(request: Int) {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "application/json"
        }
        startActivityForResult(intent, request)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(canvas)
        }
        val scroll = ScrollView(this)
        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(17), dp(18), dp(17), dp(25))
        }
        scroll.addView(page, ViewGroup.LayoutParams(-1, -2))

        val hero = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(19), dp(21), dp(19), dp(20))
            background = GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                intArrayOf(0xFF0D2119.toInt(), 0xFF20563A.toInt())
            ).apply { cornerRadius = dp(20).toFloat() }
        }
        hero.addView(txt("CAPXUS TRADING", 23f, 0xFFFFFFFF.toInt(), true))
        hero.addView(txt("GROW MORE  •  SMARTER MARKET RESEARCH", 10f, 0xFFC4D8CB.toInt(), true))
        hero.addView(txt("●  PAPER MODE ACTIVE     |     LIVE ORDERS DISABLED", 10f, 0xFFB8EBC7.toInt(), true).apply {
            setPadding(0, dp(14), 0, 0)
        })
        page.addView(hero, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(18) })

        page.addView(txt("TRADING OVERVIEW", 10f, muted, true))
        page.addView(txt("Good trading starts with discipline.", 19f, ink, true).apply {
            setPadding(0, dp(3), 0, dp(12))
        })

        val capital = card(page)
        capital.addView(txt("TOTAL PAPER CAPITAL", 10f, muted, true))
        capitalValue = txt(formatter.format(50000.0), 29f, dark, true)
        capital.addView(capitalValue)
        capital.addView(txt("Simulated account balance • Snapshot from journal", 10f, muted))
        val stats = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, dp(13), 0, 0) }
        openValue = metric(stats, "OPEN POSITIONS", "0")
        pnlValue = metric(stats, "TOTAL P&L", "₹0.00", green)
        capital.addView(stats)

        val scanner = card(page)
        title(scanner, "Market scanner", "NSE stock F&O universe")
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(11), 0, dp(5))
        }
        row.addView(txt("Configured symbols", 12f, muted), LinearLayout.LayoutParams(0, -2, 1f))
        row.addView(txt("218 STOCKS", 12f, green, true))
        scanner.addView(row)
        scanner.addView(txt(
            "Scanner runs in Termux. This app currently shows imported snapshots and does not stream live Kotak Neo quotes.",
            11f, muted
        ))

        val paper = card(page)
        title(paper, "Paper trading desk", "Positions • P&L • Risk status")
        lockValue = txt("Daily loss lock: NOT ACTIVE", 12f, green, true).apply {
            setPadding(0, dp(9), 0, dp(7))
        }
        paper.addView(lockValue)
        paper.addView(button("IMPORT PAPER JOURNAL") { chooseJson(REQUEST_JOURNAL) })
        paperResult = txt("No journal imported in this session.", 11f, muted)
        paper.addView(paperResult)

        val strategy = card(page)
        title(strategy, "GROW MORE strategy", "SMC + ICT research framework")
        strategy.addView(txt(
            "Market Structure  •  BOS / CHOCH  •  Liquidity Sweeps\nOrder Blocks  •  Fair Value Gaps  •  Premium / Discount",
            11f, muted
        ))
        strategy.addView(txt(
            "Signals remain watch-only until all confirmation rules pass. No win rate or profit is guaranteed.",
            11f, 0xFF8A5A16.toInt()
        ))

        val backtest = card(page)
        title(backtest, "Strategy performance", "Import a locally generated backtest report")
        backtest.addView(button("IMPORT BACKTEST REPORT") { chooseJson(REQUEST_REPORT) })
        reportResult = txt("No backtest report imported yet.", 11f, muted)
        backtest.addView(reportResult)

        val risk = card(page)
        title(risk, "Risk management", "Capital protection controls")
        listOf(
            "Maximum account allocation: 80%",
            "Planned stop budget: 3% of deployed capital",
            "Hard stop cap: 5% of deployed capital",
            "Daily loss lock: 10% of permitted trading fund",
            "Broker order execution: DISABLED"
        ).forEach { risk.addView(txt("•  $it", 11f, muted)) }

        page.addView(txt("CAPXUS TRADING  •  BUILT FOR DISCIPLINED PAPER TESTING", 9f, muted, true))
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
    }

    @Deprecated("Deprecated Android API retained for broad device compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (resultCode != RESULT_OK) return
        val uri: Uri = data?.data ?: return
        try {
            val raw = contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
                ?: throw IllegalArgumentException("Could not read selected JSON file.")
            val root = JSONObject(raw)

            if (requestCode == REQUEST_JOURNAL) {
                val openCount = root.optJSONArray("open_positions")?.length() ?: 0
                val closedCount = root.optJSONArray("closed_positions")?.length() ?: 0
                val capital = root.optDouble("capital", 50000.0)
                val realized = root.optDouble("realized_pnl", 0.0)
                val unrealized = root.optDouble("unrealized_pnl", 0.0)
                val total = realized + unrealized
                val dailyLock = root.optBoolean("daily_loss_locked", false)
                capitalValue.text = formatter.format(capital)
                openValue.text = openCount.toString()
                pnlValue.text = formatter.format(total)
                pnlValue.setTextColor(if (total < 0) 0xFFB3261E.toInt() else green)
                lockValue.text = "Daily loss lock: " + if (dailyLock) "ACTIVE" else "NOT ACTIVE"
                lockValue.setTextColor(if (dailyLock) 0xFFB3261E.toInt() else green)
                paperResult.text =
                    "JOURNAL IMPORTED • SIMULATION ONLY\n" +
                    "Closed positions: $closedCount\n" +
                    "Realized P&L: ${formatter.format(realized)}\n" +
                    "Unrealized P&L: ${formatter.format(unrealized)}\n" +
                    "Last scan: ${root.optString("last_scan_at", "Unknown")}\n" +
                    "Imported snapshot only; refresh from Termux for new data."
                return
            }

            if (requestCode == REQUEST_REPORT) {
                val aggregate = root.optJSONObject("aggregate")
                    ?: root.optJSONObject("test_aggregate_all_symbols")
                    ?: throw IllegalArgumentException("Report has no aggregate summary.")
                val trades = aggregate.optInt("trades", 0)
                val wins = aggregate.optInt("wins", 0)
                val losses = aggregate.optInt("losses", 0)
                val winRate = aggregate.optDouble("win_rate_pct", 0.0)
                val net = aggregate.optDouble(
                    "sum_of_per_symbol_net_points_per_unit",
                    aggregate.optDouble("net_pnl", 0.0)
                )
                val errors = if (root.opt("errors") is org.json.JSONArray)
                    (root.optJSONArray("errors")?.length() ?: 0) else root.optInt("errors", 0)
                val symbols = root.optInt(
                    "symbols_backtested",
                    root.optInt("symbols_tested", root.optInt("files_found", 0))
                )
                reportResult.text =
                    "REPORT IMPORTED\nSymbols: $symbols  •  Trades: $trades\n" +
                    "Wins: $wins  •  Losses: $losses\n" +
                    "Win rate: ${String.format(Locale.US, "%.2f", winRate)}%\n" +
                    "Net points/unit: ${String.format(Locale.US, "%.2f", net)}\n" +
                    "Reported errors: $errors\nPoints are not rupee profit or option returns."
                return
            }
        } catch (e: Exception) {
            val message = "Import failed: " + (e.message ?: "Invalid JSON")
            if (requestCode == REQUEST_JOURNAL) paperResult.text = message
            else reportResult.text = message
        }
    }

    companion object {
        private const val REQUEST_REPORT = 4102
        private const val REQUEST_JOURNAL = 4103
    }
}
