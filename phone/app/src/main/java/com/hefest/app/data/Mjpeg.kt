package com.hefest.app.data

import java.io.BufferedInputStream
import java.io.ByteArrayOutputStream
import java.io.InputStream

/**
 * Splits a multipart/x-mixed-replace MJPEG stream (Hercules /stream.mjpg) into
 * JPEG frames. Reads each part's Content-Length when the server sends one (Hercules
 * does), and otherwise scans for the JPEG end marker. Pure JVM: unit-tested.
 */
class MjpegReader(input: InputStream) {

    private val ins = BufferedInputStream(input, 64 * 1024)

    /** The next JPEG, or null at the end of the stream. */
    fun next(): ByteArray? {
        var length = -1
        // Part headers: skip the boundary line and read until the blank line.
        while (true) {
            val line = readLine() ?: return null
            if (line.isEmpty()) {
                if (length >= 0 || sawHeader) break else continue
            }
            if (line.startsWith("--")) { sawHeader = true; continue }
            val colon = line.indexOf(':')
            if (colon > 0) {
                sawHeader = true
                if (line.substring(0, colon).trim().equals("Content-Length", ignoreCase = true)) {
                    length = line.substring(colon + 1).trim().toIntOrNull() ?: -1
                }
            }
        }
        sawHeader = false
        return if (length >= 0) readExactly(length) else readUntilEoi()
    }

    private var sawHeader = false

    private fun readLine(): String? {
        val out = ByteArrayOutputStream(64)
        while (true) {
            val b = ins.read()
            if (b < 0) return if (out.size() == 0) null else out.toString(Charsets.ISO_8859_1.name())
            if (b == '\n'.code) break
            if (b != '\r'.code) out.write(b)
            if (out.size() > 4096) break // not a header line; resync on the next one
        }
        return out.toString(Charsets.ISO_8859_1.name())
    }

    private fun readExactly(n: Int): ByteArray? {
        val buf = ByteArray(n)
        var off = 0
        while (off < n) {
            val r = ins.read(buf, off, n - off)
            if (r < 0) return null
            off += r
        }
        return buf
    }

    private fun readUntilEoi(): ByteArray? {
        val out = ByteArrayOutputStream(128 * 1024)
        var prev = -1
        while (true) {
            val b = ins.read()
            if (b < 0) return null
            out.write(b)
            if (prev == 0xFF && b == 0xD9) return out.toByteArray()
            prev = b
            if (out.size() > MAX_FRAME) return null
        }
    }

    private companion object {
        const val MAX_FRAME = 8 * 1024 * 1024
    }
}
