package com.whiteknightcapital.growmore

import android.app.Activity
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject
import java.text.NumberFormat
import java.util.Locale

class MainActivity : Activity() {
    private val ink = 0xFFEAF2EC.toInt()
    private val muted = 0xFF91A69A.toInt()
    private val green = 0xFF35C477.toInt()
    private val bg = 0xFF08130F.toInt()
    private val panel = 0xFF12221A.toInt()
    private val line = 0xFF263A2E.toInt()
    private val red = 0xFFFF7777.toInt()
    private val money = NumberFormat.getCurrencyInstance(Locale("en", "IN"))
    private lateinit var content: LinearLayout
    private lateinit var nav: LinearLayout
    private var activeTab = "HOME"
    private var journal: JSONObject? = null
    private var report: JSONObject? = null
    private var scan: JSONObject? = null
    private var capital = 50000.0

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
    private fun label(value: String, size: Float = 13f, color: Int = ink, bold: Boolean = false): TextView =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) setTypeface(typeface, Typeface.BOLD)
            setPadding(0, dp(3), 0, dp(3))
        }

    private fun box(parent: LinearLayout, padding: Int = 16): LinearLayout {
        val v = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(padding), dp(padding), dp(padding), dp(padding))
            background = GradientDrawable().apply {
                setColor(panel)
                cornerRadius = dp(17).toFloat()
                setStroke(dp(1), line)
            }
        }
        parent.addView(v, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(12) })
        return v
    }

    private fun heading(parent: LinearLayout, title: String, sub: String = "") {
        parent.addView(label(title, 17f, ink, true))
        if (sub.isNotBlank()) parent.addView(label(sub, 11f, muted))
    }

    private fun action(caption: String, onClick: () -> Unit): Button = Button(this).apply {
        text = caption
        textSize = 11f
        isAllCaps = false
        setTextColor(0xFF07130D.toInt())
        backgroundTintList = ColorStateList.valueOf(green)
        setOnClickListener { onClick() }
    }

    private fun metric(parent: LinearLayout, title: String, value: String, valueColor: Int = ink) {
        val c = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(12), dp(8), dp(12))
            background = GradientDrawable().apply {
                setColor(0xFF1A3024.toInt())
                cornerRadius = dp(13).toFloat()
            }
        }
        c.addView(label(title, 10f, muted, true))
        c.addView(label(value, 17f, valueColor, true))
        parent.addView(c, LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(7) })
    }

    private fun openPicker(request: Int) {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "application/json"
        }
        startActivityForResult(i, request)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(bg)
        }
        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(18), dp(15), dp(18), dp(13))
        }
        val brand = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        brand.addView(label("CAPXUS", 20f, ink, true))
        brand.addView(label("TRADING TERMINAL  •  GROW MORE", 9f, muted, true))
        top.addView(brand, LinearLayout.LayoutParams(0, -2, 1f))
        val chip = TextView(this).apply {
            text = "● PAPER"
            textSize = 10f
            setTextColor(green)
            setPadding(dp(11), dp(7), dp(11), dp(7))
            background = GradientDrawable().apply {
                setColor(0xFF1B3527.toInt())
                cornerRadius = dp(30).toFloat()
                setStroke(dp(1), 0xFF315A40.toInt())
            }
        }
        top.addView(chip)
        root.addView(top)

        val scroll = ScrollView(this).apply { isFillViewport = true }
        content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(8), dp(16), dp(18))
        }
        scroll.addView(content, ViewGroup.LayoutParams(-1, -2))
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        nav = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(dp(5), dp(8), dp(5), dp(8))
            background = GradientDrawable().apply {
                setColor(0xFF0D1C14.toInt())
                setStroke(dp(1), line)
            }
        }
        root.addView(nav, LinearLayout.LayoutParams(-1, -2))
        setContentView(root)
        showTab("HOME")
    }

    private fun addNav() {
        nav.removeAllViews()
        val tabs = listOf("HOME", "SCANNER", "TRADES", "JOURNAL", "SETTINGS")
        tabs.forEach { tab ->
            val active = activeTab == tab
            val b = TextView(this).apply {
                text = when (tab) {
                    "HOME" -> "⌂\nHome"
                    "SCANNER" -> "⌕\nScanner"
                    "TRADES" -> "⇄\nTrades"
                    "JOURNAL" -> "▤\nJournal"
                    else -> "⚙\nSettings"
                }
                gravity = Gravity.CENTER
                textSize = 10f
                setTextColor(if (active) green else muted)
                setPadding(dp(2), dp(5), dp(2), dp(5))
                setOnClickListener { showTab(tab) }
            }
            nav.addView(b, LinearLayout.LayoutParams(0, -2, 1f))
        }
    }

    private fun showTab(tab: String) {
        activeTab = tab
        addNav()
        content.removeAllViews()
        when (tab) {
            "HOME" -> home()
            "SCANNER" -> scanner()
            "TRADES" -> trades()
            "JOURNAL" -> journalPage()
            else -> settings()
        }
    }

    private fun home() {
        val hero = box(content, 18)
        hero.background = GradientDrawable(
            GradientDrawable.Orientation.TL_BR,
            intArrayOf(0xFF173D29.toInt(), 0xFF10241A.toInt())
        ).apply { cornerRadius = dp(19).toFloat() }
        hero.addView(label("GOOD EVENING", 10f, 0xFFB4D9C1.toInt(), true))
        hero.addView(label("Trade with a plan.\nProtect your capital.", 23f, ink, true))
        hero.addView(label("SMC + ICT  |  SELECTIVE STOCK F&O RESEARCH", 10f, 0xFFB4D9C1.toInt()))
        hero.addView(label("PAPER MODE ACTIVE  •  LIVE ORDERS DISABLED", 10f, green, true))

        val j = journal
        val pnl = (j?.optDouble("realized_pnl", 0.0) ?: 0.0) +
            (j?.optDouble("unrealized_pnl", 0.0) ?: 0.0)
        val opens = j?.optJSONArray("open_positions")?.length() ?: 0
        val stats = box(content)
        heading(stats, "Account overview", "Imported paper journal snapshot")
        stats.addView(label("TOTAL PAPER CAPITAL", 10f, muted, true))
        stats.addView(label(money.format(j?.optDouble("capital", capital) ?: capital), 28f, ink, true))
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, dp(12), 0, 0) }
        metric(row, "OPEN TRADES", opens.toString())
        metric(row, "TOTAL P&L", money.format(pnl), if (pnl < 0) red else green)
        stats.addView(row)
        val quick = box(content)
        heading(quick, "Quick actions", "Your trading workspace")
        quick.addView(action("OPEN MARKET SCANNER") { showTab("SCANNER") })
        quick.addView(action("VIEW PAPER TRADES") { showTab("TRADES") })
        val status = box(content)
        heading(status, "System status")
        status.addView(label("● Strategy: GROW MORE", 12f, green, true))
        status.addView(label("● Broker: read-only data workflow", 12f, muted))
        status.addView(label("● Execution: disabled", 12f, muted))
        status.addView(label(if (scan == null) "Latest scan: not imported" else "Latest scan: snapshot loaded", 12f, muted))
    }

    private fun scanner() {
        val c = box(content)
        heading(c, "Stock F&O scanner", "218 configured underlying symbols")
        c.addView(label("Import the latest_scan.json generated by the Termux scanner. This screen displays a saved snapshot; it does not stream live prices or run scans in the background.", 12f, muted))
        c.addView(action("IMPORT LATEST SCAN JSON") { openPicker(REQUEST_SCAN) })
        val s = scan
        if (s == null) {
            c.addView(label("No scan snapshot loaded.", 12f, muted))
        } else {
            c.addView(label("SCAN SNAPSHOT LOADED", 12f, green, true))
            c.addView(label("Generated: " + s.optString("generated_at", s.optString("created_at", "Timestamp unavailable")), 11f, muted))
            c.addView(label("Review the source JSON for per-symbol setups. Only confirmed setups should be considered; watch-only is not an entry signal.", 11f, muted))
            val keys = s.keys()
            var shown = 0
            while (keys.hasNext() && shown < 12) {
                val k = keys.next()
                val v = s.opt(k)
                if (v is JSONArray) c.addView(label("$k: ${v.length()} records", 12f, ink))
                shown++
            }
        }
        val note = box(content)
        heading(note, "Signal discipline")
        note.addView(label("BOS / CHOCH + liquidity context + displacement + entry confirmation. If conditions are incomplete, keep the symbol on WATCH ONLY.", 12f, muted))
    }

    private fun trades() {
        val c = box(content)
        heading(c, "Paper trading desk", "Open and closed simulated positions")
        c.addView(action("REFRESH FROM JOURNAL JSON") { openPicker(REQUEST_JOURNAL) })
        val j = journal
        if (j == null) {
            c.addView(label("Import your paper_trading_journal.json to view positions.", 12f, muted))
            return
        }
        val open = j.optJSONArray("open_positions") ?: JSONArray()
        val closed = j.optJSONArray("closed_positions") ?: JSONArray()
        c.addView(label("OPEN POSITIONS  •  ${open.length()}", 13f, green, true))
        renderPositions(c, open)
        c.addView(label("CLOSED POSITIONS  •  ${closed.length()}", 13f, ink, true))
        renderPositions(c, closed)
    }

    private fun renderPositions(parent: LinearLayout, items: JSONArray) {
        if (items.length() == 0) {
            parent.addView(label("No positions recorded.", 11f, muted))
            return
        }
        for (i in 0 until minOf(items.length(), 30)) {
            val item = items.optJSONObject(i) ?: continue
            val parts = mutableListOf<String>()
            val it = item.keys()
            while (it.hasNext()) {
                val k = it.next()
                val v = item.opt(k)
                if (v !is JSONObject && v !is JSONArray) parts.add("$k: $v")
            }
            parent.addView(label(parts.take(7).joinToString("   •   "), 11f, muted))
        }
    }

    private fun journalPage() {
        val c = box(content)
        heading(c, "Trading journal", "Paper session history and research report")
        c.addView(action("IMPORT PAPER JOURNAL") { openPicker(REQUEST_JOURNAL) })
        val j = journal
        if (j != null) {
            c.addView(label("JOURNAL LOADED", 12f, green, true))
            c.addView(label("Capital: " + money.format(j.optDouble("capital", capital)), 12f, ink))
            c.addView(label("Realized P&L: " + money.format(j.optDouble("realized_pnl", 0.0)), 12f, muted))
            c.addView(label("Unrealized P&L: " + money.format(j.optDouble("unrealized_pnl", 0.0)), 12f, muted))
            c.addView(label("Daily loss lock: " + if (j.optBoolean("daily_loss_locked", false)) "ACTIVE" else "NOT ACTIVE", 12f, muted))
            c.addView(label("Last scan: " + j.optString("last_scan_at", "Unknown"), 11f, muted))
        } else c.addView(label("No paper journal imported.", 12f, muted))

        val r = box(content)
        heading(r, "Backtest report", "Historical strategy validation")
        r.addView(action("IMPORT BACKTEST REPORT") { openPicker(REQUEST_REPORT) })
        report?.let { obj ->
            val a = obj.optJSONObject("aggregate") ?: obj.optJSONObject("test_aggregate_all_symbols") ?: obj
            r.addView(label("Trades: ${a.optInt("trades", 0)}  •  Wins: ${a.optInt("wins", 0)}  •  Losses: ${a.optInt("losses", 0)}", 12f, ink))
            r.addView(label("Win rate: ${a.optDouble("win_rate_pct", 0.0)}%", 12f, green, true))
            r.addView(label("Historical points are not rupee profit or option returns. Costs may not be included.", 11f, muted))
        } ?: r.addView(label("No backtest report imported.", 12f, muted))
    }

    private fun settings() {
        val c = box(content)
        heading(c, "Account settings", "Paper trading configuration")
        c.addView(label("Paper capital target", 11f, muted))
        val input = EditText(this).apply {
            setText(capital.toLong().toString())
            setTextColor(ink)
            setHintTextColor(muted)
            hint = "Enter capital in rupees"
            inputType = 2
            setPadding(dp(12), dp(9), dp(12), dp(9))
            background = GradientDrawable().apply {
                setColor(0xFF1A3024.toInt())
                cornerRadius = dp(10).toFloat()
            }
        }
        c.addView(input)
        c.addView(action("SAVE DISPLAY CAPITAL") {
            val value = input.text.toString().toDoubleOrNull()
            if (value != null && value > 0) {
                capital = value
                showTab("SETTINGS")
            } else input.error = "Enter a valid amount"
        })
        val risk = box(content)
        heading(risk, "Safety controls")
        listOf(
            "Paper mode only — no broker orders",
            "Scanner and journal data are imported snapshots",
            "Verify risk limits in the Python engine before relying on them",
            "No guaranteed accuracy, fills, or profits"
        ).forEach { risk.addView(label("•  $it", 12f, muted)) }
        risk.addView(label("App version 1.1 • Logo artwork pending", 10f, muted))
    }

    @Deprecated("Deprecated API retained for broad device compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (resultCode != RESULT_OK) return
        val uri: Uri = data?.data ?: return
        try {
            val raw = contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
                ?: throw IllegalArgumentException("Unable to read JSON")
            val obj = JSONObject(raw)
            when (requestCode) {
                REQUEST_JOURNAL -> {
                    journal = obj
                    capital = obj.optDouble("capital", capital)
                    showTab("TRADES")
                }
                REQUEST_REPORT -> {
                    report = obj
                    showTab("JOURNAL")
                }
                REQUEST_SCAN -> {
                    scan = obj
                    showTab("SCANNER")
                }
            }
        } catch (e: Exception) {
            val error = box(content)
            error.addView(label("Import failed: " + (e.message ?: "Invalid JSON"), 12f, red))
        }
    }

    companion object {
        private const val REQUEST_REPORT = 4102
        private const val REQUEST_JOURNAL = 4103
        private const val REQUEST_SCAN = 4104
    }
}
