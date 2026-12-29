package com.gbsmv.jarvis

import android.app.Activity
import android.app.AlertDialog
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.content.Context
import android.content.SharedPreferences
import android.net.Uri
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import android.view.Gravity
import android.view.inputmethod.EditorInfo
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URI
import java.net.URL
import java.nio.charset.StandardCharsets
import java.util.concurrent.Executors
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : Activity() {
    private val worker = Executors.newSingleThreadExecutor()
    private val mainHandler = Handler(Looper.getMainLooper())
    private lateinit var preferences: SharedPreferences
    private lateinit var messages: LinearLayout
    private lateinit var scroll: ScrollView
    private lateinit var composer: EditText
    private lateinit var sendButton: Button
    private lateinit var statusLabel: TextView
    private lateinit var providerLabel: TextView

    private var baseUrl = DEFAULT_BASE_URL
    private var apiKey = ""
    private var conversationId: String? = null
    private var busy = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        preferences = getSharedPreferences("jarvis_mobile", Context.MODE_PRIVATE)
        baseUrl = preferences.getString("base_url", DEFAULT_BASE_URL) ?: DEFAULT_BASE_URL
        apiKey = loadEncryptedApiKey()
        conversationId = preferences.getString("conversation_id", null)
        window.statusBarColor = color(BACKGROUND)
        window.navigationBarColor = color(BACKGROUND)
        buildScreen()
        checkConnection()

        val savedId = conversationId
        if (!savedId.isNullOrBlank()) {
            loadConversation(savedId)
        } else {
            showWelcome()
        }
    }

    override fun onDestroy() {
        worker.shutdownNow()
        super.onDestroy()
    }

    private fun buildScreen() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(color(BACKGROUND))
            setPadding(dp(18), dp(14), dp(18), dp(10))
        }

        val header = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val brandColumn = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }
        brandColumn.addView(TextView(this).apply {
            text = "JARVIS"
            textSize = 25f
            letterSpacing = 0.18f
            setTextColor(color(ACCENT))
            typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
        })
        brandColumn.addView(TextView(this).apply {
            text = "PERSONAL INTELLIGENCE"
            textSize = 9f
            letterSpacing = 0.16f
            setTextColor(color(MUTED))
        })
        header.addView(brandColumn)
        header.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f))
        statusLabel = TextView(this).apply {
            text = "● OFFLINE"
            textSize = 10f
            letterSpacing = 0.06f
            setTextColor(color(WARNING))
            gravity = Gravity.CENTER
            setPadding(dp(10), dp(8), dp(10), dp(8))
            background = rounded(SURFACE, 40f)
        }
        header.addView(statusLabel)
        root.addView(header, LinearLayout.LayoutParams(-1, dp(58)))

        val actions = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(12), 0, dp(12))
        }
        actions.addView(actionButton("＋ Novo") { newConversation() },
            LinearLayout.LayoutParams(0, dp(42), 1f).apply { marginEnd = dp(6) })
        actions.addView(actionButton("☷ Histórico") { showHistory() },
            LinearLayout.LayoutParams(0, dp(42), 1f).apply {
                marginStart = dp(3)
                marginEnd = dp(3)
            })
        actions.addView(actionButton("⚙") { showSettings() },
            LinearLayout.LayoutParams(dp(48), dp(42)).apply { marginStart = dp(6) })
        root.addView(actions)

        scroll = ScrollView(this).apply {
            isFillViewport = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
        }
        messages = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(2), dp(8), dp(2), dp(18))
        }
        scroll.addView(messages, android.widget.FrameLayout.LayoutParams(-1, -2))
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        providerLabel = TextView(this).apply {
            text = "CORE LOCAL • AGUARDANDO CONEXÃO"
            textSize = 9f
            letterSpacing = 0.08f
            gravity = Gravity.CENTER
            setTextColor(color(MUTED))
            setPadding(0, dp(5), 0, dp(10))
        }
        root.addView(providerLabel)

        val inputRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        composer = EditText(this).apply {
            hint = "Converse com o JARVIS..."
            setHintTextColor(color(MUTED))
            setTextColor(color(TEXT))
            textSize = 15f
            maxLines = 4
            minLines = 1
            setPadding(dp(15), dp(11), dp(15), dp(11))
            background = rounded(SURFACE, 18f, STROKE)
            imeOptions = EditorInfo.IME_ACTION_SEND
            inputType = android.text.InputType.TYPE_CLASS_TEXT or
                android.text.InputType.TYPE_TEXT_FLAG_CAP_SENTENCES or
                android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == EditorInfo.IME_ACTION_SEND) {
                    sendCurrentMessage()
                    true
                } else {
                    false
                }
            }
        }
        inputRow.addView(composer, LinearLayout.LayoutParams(0, -2, 1f))
        sendButton = actionButton("↑") { sendCurrentMessage() }.apply {
            textSize = 21f
            setTextColor(color(BACKGROUND))
            background = rounded(ACCENT, 16f)
        }
        inputRow.addView(sendButton, LinearLayout.LayoutParams(dp(52), dp(52)).apply {
            marginStart = dp(9)
        })
        root.addView(inputRow)

        setContentView(root)
    }

    private fun actionButton(label: String, action: () -> Unit): Button {
        return Button(this).apply {
            text = label
            textSize = 12f
            isAllCaps = false
            setTextColor(color(TEXT))
            background = rounded(SURFACE, 14f, STROKE)
            minHeight = dp(40)
            minimumHeight = dp(40)
            setPadding(dp(6), 0, dp(6), 0)
            setOnClickListener { action() }
        }
    }

    private fun showWelcome() {
        addMessage(
            "assistant",
            "Olá. Esta é a interface móvel do JARVIS.\n\n" +
                "Quando o JARVIS Core estiver em execução no Termux, " +
                "envie uma mensagem por aqui. A inteligência usada na resposta " +
                "depende do provedor configurado no Core."
        )
    }

    private fun addMessage(role: String, content: String) {
        val isUser = role == "user"
        val wrapper = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = if (isUser) Gravity.END else Gravity.START
            setPadding(0, dp(4), 0, dp(8))
        }

        val label = TextView(this).apply {
            text = if (isUser) "VOCÊ" else "J.A.R.V.I.S"
            textSize = 9f
            letterSpacing = 0.12f
            setTextColor(color(if (isUser) MUTED else ACCENT))
            setPadding(dp(3), 0, dp(3), dp(5))
        }
        wrapper.addView(label)

        val bubble = TextView(this).apply {
            text = content
            textSize = 15f
            setTextColor(color(TEXT))
            setLineSpacing(dp(3).toFloat(), 1f)
            setPadding(dp(14), dp(12), dp(14), dp(12))
            maxWidth = dp(310)
            background = rounded(if (isUser) USER_BUBBLE else SURFACE, 17f,
                if (isUser) null else STROKE)
        }
        wrapper.addView(bubble, LinearLayout.LayoutParams(-2, -2))
        messages.addView(wrapper, LinearLayout.LayoutParams(-1, -2))
        scroll.post { scroll.fullScroll(View.FOCUS_DOWN) }
    }

    private fun clearMessages() {
        messages.removeAllViews()
    }

    private fun setBusy(value: Boolean) {
        busy = value
        sendButton.isEnabled = !value
        sendButton.alpha = if (value) 0.45f else 1f
        composer.isEnabled = !value
        if (value) {
            statusLabel.text = "● PROCESSANDO"
            statusLabel.setTextColor(color(ACCENT))
        }
    }

    private fun sendCurrentMessage() {
        if (busy) return
        val message = composer.text.toString().trim()
        if (message.isEmpty()) return
        if (message.length > 4000) {
            Toast.makeText(this, "A mensagem pode ter no máximo 4.000 caracteres.", Toast.LENGTH_LONG).show()
            return
        }

        addMessage("user", message)
        composer.setText("")
        setBusy(true)
        val urlSnapshot = baseUrl
        val keySnapshot = apiKey
        val selectedConversation = conversationId

        worker.execute {
            try {
                val payload = JSONObject().put("message", message)
                if (!selectedConversation.isNullOrBlank()) {
                    payload.put("conversation_id", selectedConversation)
                }
                val result = requestJson(urlSnapshot, "POST", "/chat", payload, keySnapshot)
                val answer = result.optString("response", "")
                if (answer.isBlank()) throw IOException("O Core retornou uma resposta vazia.")
                val returnedId = result.optString("conversation_id", "")
                val provider = result.optString("provider", "desconhecido")
                mainHandler.post {
                    if (urlSnapshot == baseUrl) {
                        if (returnedId.isNotBlank()) {
                            conversationId = returnedId
                            preferences.edit().putString("conversation_id", returnedId).apply()
                        }
                        addMessage("assistant", answer)
                        providerLabel.text = "PROVEDOR: " + provider.uppercase() +
                            if (provider == "mock") " • RESPOSTA SIMULADA" else " • CONECTADO"
                        statusLabel.text = "● ONLINE"
                        statusLabel.setTextColor(color(ACCENT))
                    }
                    setBusy(false)
                }
            } catch (error: Exception) {
                mainHandler.post {
                    addMessage("assistant", "Não consegui falar com o Core.\n\n" +
                        (error.message ?: "Verifique se o servidor está ativo no Termux."))
                    statusLabel.text = "● SEM CONEXÃO"
                    statusLabel.setTextColor(color(WARNING))
                    providerLabel.text = "CONFIRA O TERMUX E O ENDEREÇO DA API"
                    setBusy(false)
                }
            }
        }
    }

    private fun checkConnection() {
        statusLabel.text = "● CONECTANDO"
        statusLabel.setTextColor(color(ACCENT))
        val urlSnapshot = baseUrl
        val keySnapshot = apiKey
        worker.execute {
            try {
                val health = requestJson(urlSnapshot, "GET", "/health", accessKey = keySnapshot)
                val provider = health.optString("provider", "desconhecido")
                val mode = health.optString("mode", "unknown")
                mainHandler.post {
                    if (baseUrl == urlSnapshot) {
                        statusLabel.text = "● ONLINE"
                        statusLabel.setTextColor(color(ACCENT))
                        providerLabel.text = "CORE ONLINE • " + provider.uppercase() +
                            if (mode == "simulated") " (SIMULADO)" else ""
                    }
                }
            } catch (_: Exception) {
                mainHandler.post {
                    if (baseUrl == urlSnapshot) {
                        statusLabel.text = "● OFFLINE"
                        statusLabel.setTextColor(color(WARNING))
                        providerLabel.text = "INICIE O JARVIS CORE PELO TERMUX"
                    }
                }
            }
        }
    }

    private fun loadConversation(id: String) {
        val urlSnapshot = baseUrl
        val keySnapshot = apiKey
        worker.execute {
            try {
                val result = requestJson(
                    urlSnapshot, "GET", "/conversations/" + Uri.encode(id) + "?limit=100",
                    accessKey = keySnapshot
                )
                val array = result.optJSONArray("messages") ?: JSONArray()
                mainHandler.post {
                    if (conversationId == id && baseUrl == urlSnapshot) {
                        clearMessages()
                        if (array.length() == 0) {
                            showWelcome()
                        } else {
                            for (index in 0 until array.length()) {
                                val item = array.getJSONObject(index)
                                addMessage(item.optString("role"), item.optString("content"))
                            }
                        }
                    }
                }
            } catch (error: Exception) {
                mainHandler.post {
                    if (conversationId == id) {
                        showWelcome()
                        Toast.makeText(this, "Não consegui carregar o histórico: " +
                            (error.message ?: "erro de conexão"), Toast.LENGTH_LONG).show()
                    }
                }
            }
        }
    }

    private fun newConversation() {
        conversationId = null
        preferences.edit().remove("conversation_id").apply()
        clearMessages()
        showWelcome()
        Toast.makeText(this, "Nova conversa pronta.", Toast.LENGTH_SHORT).show()
    }

    private fun showHistory() {
        val urlSnapshot = baseUrl
        val keySnapshot = apiKey
        statusLabel.text = "● CARREGANDO"
        worker.execute {
            try {
                val result = requestJson(
                    urlSnapshot, "GET", "/conversations?limit=30", accessKey = keySnapshot
                )
                val array = result.optJSONArray("conversations") ?: JSONArray()
                val ids = ArrayList<String>()
                val labels = ArrayList<String>()
                for (index in 0 until array.length()) {
                    val item = array.getJSONObject(index)
                    val id = item.optString("id")
                    ids.add(id)
                    val title = item.optString("title").ifBlank { "Conversa sem título" }
                    labels.add(title + "\n" + item.optInt("message_count") +
                        " mensagens  •  " + id.take(8))
                }
                mainHandler.post {
                    statusLabel.text = "● ONLINE"
                    statusLabel.setTextColor(color(ACCENT))
                    if (labels.isEmpty()) {
                        Toast.makeText(this, "Ainda não há conversas salvas.", Toast.LENGTH_SHORT).show()
                    } else {
                        AlertDialog.Builder(this)
                            .setTitle("Histórico de conversas")
                            .setItems(labels.toTypedArray()) { _, which ->
                                conversationId = ids[which]
                                preferences.edit().putString("conversation_id", conversationId).apply()
                                clearMessages()
                                loadConversation(ids[which])
                            }
                            .setNegativeButton("Fechar", null)
                            .show()
                    }
                }
            } catch (error: Exception) {
                mainHandler.post {
                    statusLabel.text = "● OFFLINE"
                    statusLabel.setTextColor(color(WARNING))
                    Toast.makeText(this, "Não consegui buscar o histórico: " +
                        (error.message ?: "erro de conexão"), Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun showSettings() {
        val field = EditText(this).apply {
            setText(baseUrl)
            setTextColor(color(TEXT))
            setHintTextColor(color(MUTED))
            textSize = 14f
            setSingleLine(true)
            inputType = android.text.InputType.TYPE_CLASS_TEXT or
                android.text.InputType.TYPE_TEXT_VARIATION_URI
            setPadding(dp(12), dp(12), dp(12), dp(12))
            background = rounded(SURFACE, 12f, STROKE)
        }
        val keyField = EditText(this).apply {
            hint = if (apiKey.isBlank()) "Chave de acesso (mínimo 32 caracteres)" else
                "Chave já salva; deixe vazio para manter"
            setTextColor(color(TEXT))
            setHintTextColor(color(MUTED))
            textSize = 14f
            setSingleLine(true)
            inputType = android.text.InputType.TYPE_CLASS_TEXT or
                android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
            setPadding(dp(12), dp(12), dp(12), dp(12))
            background = rounded(SURFACE, 12f, STROKE)
        }
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(8), dp(20), 0)
            addView(TextView(this@MainActivity).apply {
                text = "Endereço do Core"
                textSize = 12f
                setTextColor(color(MUTED))
            })
            addView(field, LinearLayout.LayoutParams(-1, dp(50)))
            addView(TextView(this@MainActivity).apply {
                text = "Chave de acesso"
                textSize = 12f
                setTextColor(color(MUTED))
                setPadding(0, dp(12), 0, dp(2))
            })
            addView(keyField, LinearLayout.LayoutParams(-1, dp(50)))
            addView(TextView(this@MainActivity).apply {
                text = "Use localhost no próprio aparelho ou o IP privado do A30 na mesma rede Wi-Fi. Para conexão pela rede, a API exige uma chave forte. A chave fica criptografada neste aparelho. HTTP não criptografa o tráfego: use somente uma rede Wi-Fi confiável."
                textSize = 11f
                setTextColor(color(MUTED))
                setPadding(0, dp(10), 0, 0)
            })
        }
        AlertDialog.Builder(this)
            .setTitle("Conexão com o Core")
            .setView(content)
            .setNegativeButton("Cancelar", null)
            .setPositiveButton("Salvar", null)
            .create()
            .also { dialog ->
                dialog.setOnShowListener {
                    dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                        val candidate = field.text.toString().trim().trimEnd('/')
                        if (!isAllowedLocalUrl(candidate)) {
                            field.error = "Use localhost ou um IP privado IPv4 da rede local."
                            return@setOnClickListener
                        }
                        val enteredKey = keyField.text.toString().trim()
                        val effectiveKey = enteredKey.ifBlank { apiKey }
                        val host = URI(candidate).host?.lowercase().orEmpty()
                        val isLoopback = host in setOf("127.0.0.1", "localhost", "::1")
                        if (!isLoopback && effectiveKey.length < 32) {
                            keyField.error = "Para conexão pela rede, informe uma chave com pelo menos 32 caracteres."
                            return@setOnClickListener
                        }
                        if (enteredKey.isNotBlank()) {
                            try {
                                saveEncryptedApiKey(enteredKey)
                                apiKey = enteredKey
                            } catch (_: Exception) {
                                keyField.error = "Não consegui proteger a chave neste aparelho."
                                return@setOnClickListener
                            }
                        }
                        baseUrl = candidate
                        preferences.edit().putString("base_url", baseUrl).apply()
                        dialog.dismiss()
                        checkConnection()
                        conversationId?.let { loadConversation(it) }
                    }
                }
                dialog.show()
            }
    }

    private fun isAllowedLocalUrl(value: String): Boolean {
        return try {
            val uri = URI(value)
            val host = uri.host?.lowercase() ?: return false
            val allowedHost = host in setOf("127.0.0.1", "localhost", "::1") ||
                isPrivateLanIPv4(host)
            uri.scheme == "http" &&
                allowedHost &&
                uri.userInfo == null &&
                uri.query == null &&
                uri.fragment == null &&
                (uri.path.isNullOrEmpty() || uri.path == "/") &&
                (uri.port == -1 || uri.port in 1..65535)
        } catch (_: Exception) {
            false
        }
    }

    private fun isPrivateLanIPv4(host: String): Boolean {
        val parts = host.split(".")
        if (parts.size != 4) return false
        val octets = parts.map { it.toIntOrNull() ?: return false }
        if (octets.any { it !in 0..255 }) return false
        return octets[0] == 10 ||
            (octets[0] == 172 && octets[1] in 16..31) ||
            (octets[0] == 192 && octets[1] == 168)
    }

    @Throws(IOException::class)
    private fun requestJson(
        server: String,
        method: String,
        path: String,
        payload: JSONObject? = null,
        accessKey: String = apiKey
    ): JSONObject {
        val connection = (URL(server + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 5000
            readTimeout = 60000
            useCaches = false
            setRequestProperty("Accept", "application/json")
            if (accessKey.isNotBlank()) {
                setRequestProperty("X-API-Key", accessKey)
            }
            if (payload != null) {
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
            }
        }

        try {
            if (payload != null) {
                val bytes = payload.toString().toByteArray(StandardCharsets.UTF_8)
                connection.outputStream.use { it.write(bytes) }
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader(StandardCharsets.UTF_8)?.use { it.readText() } ?: "{}"
            val parsed = try {
                JSONObject(body)
            } catch (_: Exception) {
                JSONObject()
            }
            if (code !in 200..299) {
                throw IOException(parsed.optString("detail").ifBlank {
                    "A API respondeu com HTTP " + code + "."
                })
            }
            return parsed
        } finally {
            connection.disconnect()
        }
    }

    private fun keyStoreSecretKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val existing = keyStore.getKey(KEY_ALIAS, null) as? SecretKey
        if (existing != null) return existing

        val generator = KeyGenerator.getInstance(
            KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore"
        )
        val spec = KeyGenParameterSpec.Builder(
            KEY_ALIAS,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .build()
        generator.init(spec)
        return generator.generateKey()
    }

    private fun saveEncryptedApiKey(value: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, keyStoreSecretKey())
        val encrypted = cipher.doFinal(value.toByteArray(StandardCharsets.UTF_8))
        val packed = Base64.encodeToString(cipher.iv, Base64.NO_WRAP) + "." +
            Base64.encodeToString(encrypted, Base64.NO_WRAP)
        preferences.edit().putString(API_KEY_PREF, packed).apply()
    }

    private fun loadEncryptedApiKey(): String {
        val packed = preferences.getString(API_KEY_PREF, null) ?: return ""
        return try {
            val parts = packed.split(".", limit = 2)
            if (parts.size != 2) return ""
            val iv = Base64.decode(parts[0], Base64.NO_WRAP)
            val encrypted = Base64.decode(parts[1], Base64.NO_WRAP)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(
                Cipher.DECRYPT_MODE,
                keyStoreSecretKey(),
                GCMParameterSpec(128, iv)
            )
            String(cipher.doFinal(encrypted), StandardCharsets.UTF_8)
        } catch (_: Exception) {
            ""
        }
    }

    private fun rounded(fill: String, radius: Float, stroke: String? = null): GradientDrawable {
        return GradientDrawable().apply {
            setColor(color(fill))
            cornerRadius = dp(radius.toInt()).toFloat()
            if (stroke != null) setStroke(dp(1), color(stroke))
        }
    }

    private fun color(hex: String): Int = Color.parseColor(hex)
    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    companion object {
        private const val DEFAULT_BASE_URL = "http://127.0.0.1:8000"
        private const val KEY_ALIAS = "jarvis_core_api_key"
        private const val API_KEY_PREF = "api_key_encrypted"
        private const val BACKGROUND = "#0B111A"
        private const val SURFACE = "#151F2B"
        private const val STROKE = "#263545"
        private const val TEXT = "#E8F0F7"
        private const val MUTED = "#8093A6"
        private const val ACCENT = "#62E6C8"
        private const val WARNING = "#F2B56B"
        private const val USER_BUBBLE = "#1C3440"
    }
}
