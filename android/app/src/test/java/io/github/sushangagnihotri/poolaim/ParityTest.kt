package io.github.sushangagnihotri.poolaim

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Replays shots recorded by the desktop engine (`python tools/make_parity.py`) and expects the same result. */
class ParityTest {
    private fun rows(kind: String) = javaClass.getResource("/parity.csv")!!.readText().lines()
        .map { it.trim().split(',') }.filter { it.first() == kind }.map { row -> row.drop(1).map { it.toDouble() } }

    @Test
    fun shotsMatchTheDesktopEngine() {
        val shots = rows("shot")
        assertTrue(shots.size >= 20)
        for (row in shots) {
            val table = Table(Table.drill(row[0].toInt()))
            table.strike(row[1], row[2], row[3], row[4])
            table.settle()
            val expected = row.drop(5).chunked(3)
            assertEquals(expected.size, table.balls.size)
            table.balls.zip(expected).forEach { (ball, e) ->
                assertEquals("pocketed ${ball.number} in $row", e[2] == 1.0, ball.pocketed)
                assertEquals(e[0], ball.x, 1e-3)
                assertEquals(e[1], ball.y, 1e-3)
            }
        }
    }

    @Test
    fun aimingMatchesTheDesktopEngine() {
        val rows = rows("aim")
        assertTrue(rows.size >= 20)
        val rect = Area(0.0, 0.0, 1000.0, 500.0)
        for (r in rows) {
            val cue = P(r[0], r[1])
            val obj = P(r[2], r[3])
            val best = Geometry.bestPocket(cue, obj, rect, 12.5, obstacles = listOf(P(r[4], r[5])))
            assertEquals(r[6].toInt(), best?.index ?: -1)
            assertEquals(r[7], best?.angle ?: -1.0, 1e-6)
            val banks = Geometry.bankToPocket(obj, P(0.0, 0.0), rect.inset(12.5))
            assertEquals(r[8].toInt(), banks.size)
            assertEquals(r[9], banks.firstOrNull()?.x ?: -1.0, 1e-6)
            val end = Geometry.bankPath(cue, obj - cue, rect, 3).last()
            assertEquals(r[10], end.x, 1e-6)
            assertEquals(r[11], end.y, 1e-6)
        }
    }

    @Test
    fun layoutsAreValid() {
        assertEquals(16, Table.eightBall().map { it.number }.toSet().size)
        assertEquals(10, Table.nineBall().size)
        assertEquals(8, Table.scatter(7).size)
        repeat(Table.DRILLS) { i ->
            val table = Table(Table.drill(i))
            assertTrue(table.balls.all { table.isFree(it.x, it.y, it.number) })
        }
    }

    @Test
    fun pottedCueBallComesBack() {
        val table = Table(Table.eightBall())
        table.cue.pocketed = true
        table.respotCue()
        assertTrue(!table.cue.pocketed && table.isFree(table.cue.x, table.cue.y, 0))
    }
}
