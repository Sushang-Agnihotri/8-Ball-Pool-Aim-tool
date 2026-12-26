package io.github.sushangagnihotri.poolaim

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.sin
import kotlin.random.Random

/** Short synthesised sounds, so no recorded audio has to be shipped or licensed. */
class Sfx {
    private val click = track(0.05) { t -> (sin(2 * PI * 2300 * t) + 0.6 * sin(2 * PI * 3900 * t)) * exp(-t * 130) }
    private val rail = track(0.12) { t -> sin(2 * PI * 170 * t) * exp(-t * 45) }
    private val pocket = track(0.35) { t -> (0.7 * sin(2 * PI * 95 * t) + 0.5 * Random.nextDouble(-1.0, 1.0)) * exp(-t * 14) }

    fun play(event: Event) {
        val volume = (event.speed / 160).coerceIn(0.03, 1.0).toFloat()
        val track = when (event.kind) {
            Hit.BALL -> click
            Hit.RAIL -> rail
            Hit.POCKET -> pocket
        } ?: return
        runCatching {
            track.stop()
            track.reloadStaticData()
            track.setVolume(volume)
            track.play()
        }
    }

    fun release() = listOf(click, rail, pocket).forEach { it?.release() }

    private fun track(seconds: Double, wave: (Double) -> Double): AudioTrack? = runCatching {
        val samples = ShortArray((RATE * seconds).toInt()) { (wave(it / RATE.toDouble()).coerceIn(-1.0, 1.0) * 26000).toInt().toShort() }
        AudioTrack.Builder()
            .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).build())
            .setAudioFormat(
                AudioFormat.Builder().setSampleRate(RATE).setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build(),
            )
            .setBufferSizeInBytes(samples.size * 2).setTransferMode(AudioTrack.MODE_STATIC).build()
            .also { it.write(samples, 0, samples.size) }
    }.getOrNull()

    private companion object {
        const val RATE = 22050
    }
}
