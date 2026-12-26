package io.github.sushangagnihotri.poolaim

import android.content.Context
import android.content.SharedPreferences

/** Settings and scores. Stored on this phone only (the app has no internet permission and backup is off). */
class Prefs(context: Context) {
    val store: SharedPreferences = context.getSharedPreferences("pool_aim", Context.MODE_PRIVATE)

    val accepted get() = store.getInt("notice_version", 0) == NOTICE_VERSION
    fun accept() = store.edit().putInt("notice_version", NOTICE_VERSION).putLong("accepted_at", System.currentTimeMillis()).apply()

    val shots get() = store.getInt("shots", 0)
    val potted get() = store.getInt("potted", 0)
    val best get() = store.getInt("best", 0)
    fun addShot(pots: Int, streak: Int) =
        store.edit().putInt("shots", shots + 1).putInt("potted", potted + pots).putInt("best", maxOf(best, streak)).apply()

    val drillsDone: Set<String> get() = store.getStringSet("drills", null) ?: emptySet()
    fun drillDone(index: Int) = store.edit().putStringSet("drills", drillsDone + index.toString()).apply()

    companion object {
        /** Raise this when the notice changes in a way that people must accept again. */
        const val NOTICE_VERSION = 1
    }
}
