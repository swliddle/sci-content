import type * as mysql from "mysql2/promise";
import { createDb } from "./db.js";
import { processTalkBody } from "./process-talkbody.js";
import type { Direction } from "./process-talkbody.js";

// Column names in the sci2026 talkBody / talkBodyTranslation tables. Adjust
// here if the live schema differs (e.g. a different primary-key column name).
const COL_ID = "talkId";
const COL_TEXT = "text";
const COL_PROCESSED = "processedText";

interface TalkbodyRow extends mysql.RowDataPacket {
    talkId: number;
    text: string;
}

async function createSci2026Connection(): Promise<mysql.Connection> {
    // Connect to sci2026 database (same host/port/credentials as DB_NAME in env)
    return await createDb({ database: "sci2026" });
}

async function processTalkbodyTable(
    db: mysql.Connection,
    table: string,
    direction: Direction
): Promise<void> {
    const [rows] = await db.query<TalkbodyRow[]>(
        `SELECT ${COL_ID}, ${COL_TEXT} FROM ${table} ` +
            `WHERE ${COL_PROCESSED} IS NULL ORDER BY ${COL_ID} ASC`
    );

    if (rows.length === 0) {
        console.log(`[${table}] No records need processing`);
        return;
    }

    console.log(`[${table}] Processing ${rows.length} records (direction: ${direction})`);

    let count = 0;
    for (const row of rows) {
        const id = row.talkId;
        const processed = processTalkBody(row.text, id, direction);

        await db.execute(
            `UPDATE ${table} SET ${COL_PROCESSED} = ? WHERE ${COL_ID} = ?`,
            [processed, id]
        );

        count++;
        if (count % 100 === 0) {
            console.log(`[${table}] Processed talkId ${id} (${count}/${rows.length})`);
        }
    }

    console.log(`[${table}] Complete: ${count} records processed`);
}

export async function runProcessSci2026(): Promise<void> {
    const db = await createSci2026Connection();

    try {
        // Process English talkBody
        await processTalkbodyTable(db, "talkBody", "en");

        // Process Spanish talkBodyTranslation
        await processTalkbodyTable(db, "talkBodyTranslation", "es");
    } finally {
        await db.end();
    }
}
