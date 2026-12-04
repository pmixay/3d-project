package com.hefest.app.data

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream

class MjpegReaderTest {
    private val a = byteArrayOf(0xFF.toByte(), 0xD8.toByte(), 1, 2, 3, 0xFF.toByte(), 0xD9.toByte())
    private val b = byteArrayOf(0xFF.toByte(), 0xD8.toByte(), 9, 0xFF.toByte(), 0xD9.toByte())

    private fun part(out: ByteArrayOutputStream, jpg: ByteArray, withLength: Boolean) {
        out.write("--frame\r\nContent-Type: image/jpeg\r\n".toByteArray())
        if (withLength) out.write("Content-Length: ${jpg.size}\r\n".toByteArray())
        out.write("\r\n".toByteArray()); out.write(jpg); out.write("\r\n".toByteArray())
    }

    @Test fun readsFramesWithAndWithoutContentLength() {
        val out = ByteArrayOutputStream()
        part(out, a, true); part(out, b, false); part(out, a, true)
        val r = MjpegReader(ByteArrayInputStream(out.toByteArray()))
        assertArrayEquals(a, r.next()); assertArrayEquals(b, r.next()); assertArrayEquals(a, r.next())
        assertNull(r.next())
    }
}
