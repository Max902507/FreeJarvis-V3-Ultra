package de.freejarvis.android

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.View
import android.webkit.ConsoleMessage
import android.webkit.PermissionRequest
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.io.File
import java.util.concurrent.Executors

class MainActivity : AppCompatActivity() {
    private lateinit var webView: WebView
    private lateinit var status: TextView
    private val executor = Executors.newSingleThreadExecutor()
    private var pendingWebPermission: PermissionRequest? = null
    private var pageLoadFailed = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.decorView.systemUiVisibility = (View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY)
        val frame = FrameLayout(this)
        webView = WebView(this).apply { setBackgroundColor(0xFF05080E.toInt()) }
        status = TextView(this).apply {
            text = "JARVIS startet …"
            textSize = 20f
            setTextColor(0xFFFFFFFF.toInt())
            setBackgroundColor(0xFF10131A.toInt())
            setPadding(32, 32, 32, 32)
        }
        frame.addView(webView, FrameLayout.LayoutParams(-1, -1))
        frame.addView(status, FrameLayout.LayoutParams(-1, -1))
        setContentView(frame)
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.settings.mediaPlaybackRequiresUserGesture = false
        webView.webViewClient = object : WebViewClient() {
            override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                pageLoadFailed = false
                status.text = "JARVIS lädt die Oberfläche …"
                status.visibility = View.VISIBLE
            }

            override fun onPageFinished(view: WebView, url: String) {
                // WebView ruft onPageFinished auch nach Ladefehlern auf. Fehleranzeige deshalb nicht ausblenden.
                if (!pageLoadFailed) status.visibility = View.GONE
            }

            override fun onReceivedError(view: WebView, request: android.webkit.WebResourceRequest,
                error: android.webkit.WebResourceError) {
                if (request.isForMainFrame) {
                    pageLoadFailed = true
                    status.text = "Weboberfläche konnte nicht geladen werden.\n" +
                        (error.description?.toString() ?: "Unbekannter WebView-Fehler") +
                        "\nFehlercode: " + error.errorCode + "\nAdresse: " + request.url
                    status.visibility = View.VISIBLE
                }
            }

            override fun onReceivedHttpError(view: WebView, request: android.webkit.WebResourceRequest,
                response: android.webkit.WebResourceResponse) {
                if (request.isForMainFrame) {
                    pageLoadFailed = true
                    status.text = "JARVIS-Server meldet HTTP " + response.statusCode +
                        "\nAdresse: " + request.url
                    status.visibility = View.VISIBLE
                }
            }

            override fun onRenderProcessGone(view: WebView, detail: android.webkit.RenderProcessGoneDetail): Boolean {
                pageLoadFailed = true
                status.text = "Android WebView wurde beendet. Bitte JARVIS neu starten."
                status.visibility = View.VISIBLE
                return true
            }
        }
        webView.webChromeClient = object : WebChromeClient() {
            override fun onConsoleMessage(message: ConsoleMessage): Boolean {
                if (message.messageLevel() == ConsoleMessage.MessageLevel.ERROR) {
                    runOnUiThread {
                        pageLoadFailed = true
                        status.text = "JavaScript-Fehler:\n" + message.message() +
                            "\nDatei: " + message.sourceId() + ":" + message.lineNumber()
                        status.visibility = View.VISIBLE
                    }
                    return true
                }
                return false
            }

            override fun onPermissionRequest(request: PermissionRequest) {
                runOnUiThread {
                    val audio = request.resources.filter {
                        it == PermissionRequest.RESOURCE_AUDIO_CAPTURE
                    }.toTypedArray()
                    if (audio.isEmpty()) request.deny()
                    else if (ContextCompat.checkSelfPermission(this@MainActivity,
                            Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                        request.grant(audio)
                    } else {
                        pendingWebPermission = request
                        ActivityCompat.requestPermissions(this@MainActivity,
                            arrayOf(Manifest.permission.RECORD_AUDIO), 41)
                    }
                }
            }
        }
        startJarvis()
    }

    private fun startJarvis() {
        executor.execute {
            try {
                val root = File(filesDir, "freejarvis").apply { mkdirs() }
                copyAssetTree("freejarvis", root)
                if (!Python.isStarted()) Python.start(AndroidPlatform(this))
                val port = Python.getInstance().getModule("android_boot")
                    .callAttr("start", root.absolutePath, File(filesDir, "data").absolutePath).toInt()
                runOnUiThread {
                    status.text = "JARVIS lädt die Oberfläche …"
                    status.visibility = View.VISIBLE
                    webView.loadUrl("http://127.0.0.1:$port/")
                }
            } catch (e: Exception) {
                runOnUiThread {
                    status.text = "JARVIS konnte nicht starten.\n" +
                        (e.message ?: e.javaClass.simpleName)
                    status.visibility = View.VISIBLE
                }
            }
        }
    }

    private fun copyAssetTree(assetPath: String, destination: File) {
        val children = assets.list(assetPath) ?: emptyArray()
        if (children.isNotEmpty()) {
            destination.mkdirs()
            for (child in children) copyAssetTree("$assetPath/$child", File(destination, child))
        } else {
            destination.parentFile?.mkdirs()
            assets.open(assetPath).use { input ->
                destination.outputStream().use { output -> input.copyTo(output) }
            }
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>,
        grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 41) {
            val request = pendingWebPermission
            pendingWebPermission = null
            if (grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED)
                request?.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
            else request?.deny()
        }
    }

    override fun onDestroy() {
        executor.shutdownNow()
        webView.destroy()
        super.onDestroy()
    }
}
