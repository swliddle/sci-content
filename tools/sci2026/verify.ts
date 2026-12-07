// Verifies the TypeScript port of the sci-search highlighter prep against the
// values already stored in the database. For each row that has a stored
// RawText/TagVector, we recompute both from the stored ProcessedText and diff.
//
// Reads from the env-configured database (DB_NAME). The sci2026 schema uses
// camelCase columns: talkId, processedText, rawText, tagVector.
//
// Env knobs:
//   VERIFY_LIMIT       max rows per table to check (0/unset = all)
//   VERIFY_MAX_REPORT  max mismatch details to print per table (default 10)

import type * as mysql from "mysql2/promise";
import { createDb } from "../lib/db.js";
import { cleanHtmlString, tagVector } from "../lib/clean-html.js";
import { runMain } from "../lib/run-main.js";

interface VerifyRow extends mysql.RowDataPacket {
    talkId: number;
    processedText: string | null;
    rawText: string | null;
    tagVector: Buffer | null;
}

const SAMPLE = process.env.VERIFY_LIMIT ? parseInt(process.env.VERIFY_LIMIT, 10) : 0;
const MAX_REPORT = process.env.VERIFY_MAX_REPORT ? parseInt(process.env.VERIFY_MAX_REPORT, 10) : 10;

const TABLES = ["talkBody", "talkBodyTranslation"];

function firstCharDiff(a: string, b: string): number {
    const n = Math.min(a.length, b.length);
    for (let i = 0; i < n; i++) {
        if (a.charCodeAt(i) !== b.charCodeAt(i)) return i;
    }
    return a.length === b.length ? -1 : n;
}

function firstByteDiff(a: Buffer, b: Buffer): number {
    const n = Math.min(a.length, b.length);
    for (let i = 0; i < n; i++) {
        if (a[i] !== b[i]) return i;
    }
    return a.length === b.length ? -1 : n;
}

function snippet(s: string, pos: number, radius = 40): string {
    const start = Math.max(0, pos - radius);
    const end = Math.min(s.length, pos + radius);
    return JSON.stringify(s.slice(start, end));
}

interface Stats {
    checked: number;
    rawOk: number;
    rawBad: number;
    tagOk: number;
    tagBad: number;
}

async function verifyTable(db: mysql.Connection, table: string): Promise<Stats> {
    const limitClause = SAMPLE > 0 ? ` LIMIT ${SAMPLE}` : "";
    const [rows] = await db.query<VerifyRow[]>(
        `SELECT talkId, processedText, rawText, tagVector FROM ${table} ` +
            `WHERE rawText IS NOT NULL AND tagVector IS NOT NULL AND processedText IS NOT NULL ` +
            `ORDER BY talkId ASC${limitClause}`
    );

    const stats: Stats = { checked: 0, rawOk: 0, rawBad: 0, tagOk: 0, tagBad: 0 };
    let rawReports = 0;
    let tagReports = 0;

    console.log(`\n[${table}] comparing ${rows.length} rows with stored RawText + TagVector`);

    for (const row of rows) {
        const processed = row.processedText ?? "";
        const expectedRaw = row.rawText ?? "";
        const expectedTag = row.tagVector ?? Buffer.alloc(0);
        stats.checked++;

        const actualRaw = cleanHtmlString(processed);
        if (actualRaw === expectedRaw) {
            stats.rawOk++;
        } else {
            stats.rawBad++;
            if (rawReports < MAX_REPORT) {
                const pos = firstCharDiff(actualRaw, expectedRaw);
                console.log(
                    `  RAW  mismatch talkId ${row.talkId} @${pos} ` +
                        `(stored len=${expectedRaw.length}, ours=${actualRaw.length})`
                );
                console.log(`    stored: ${snippet(expectedRaw, pos)}`);
                console.log(`    ours  : ${snippet(actualRaw, pos)}`);
                rawReports++;
            }
        }

        const actualTag = tagVector(processed);
        if (Buffer.compare(expectedTag, actualTag) === 0) {
            stats.tagOk++;
        } else {
            stats.tagBad++;
            if (tagReports < MAX_REPORT) {
                const pos = firstByteDiff(expectedTag, actualTag);
                console.log(
                    `  TAG  mismatch talkId ${row.talkId} @${pos} ` +
                        `(stored len=${expectedTag.length}, ours=${actualTag.length})`
                );
                if (pos >= 0 && pos < processed.length) {
                    console.log(`    around: ${snippet(processed, pos)}`);
                }
                tagReports++;
            }
        }
    }

    console.log(
        `[${table}] checked=${stats.checked} ` +
            `rawText: ${stats.rawOk} ok / ${stats.rawBad} bad, ` +
            `tagVector: ${stats.tagOk} ok / ${stats.tagBad} bad`
    );

    return stats;
}

async function main(): Promise<void> {
    const db = await createDb();
    const totals: Stats = { checked: 0, rawOk: 0, rawBad: 0, tagOk: 0, tagBad: 0 };

    try {
        for (const table of TABLES) {
            const s = await verifyTable(db, table);
            totals.checked += s.checked;
            totals.rawOk += s.rawOk;
            totals.rawBad += s.rawBad;
            totals.tagOk += s.tagOk;
            totals.tagBad += s.tagBad;
        }
    } finally {
        await db.end();
    }

    console.log(
        `\n=== TOTAL checked=${totals.checked} | ` +
            `rawText ${totals.rawOk} ok / ${totals.rawBad} bad | ` +
            `tagVector ${totals.tagOk} ok / ${totals.tagBad} bad ===`
    );

    if (totals.rawBad > 0 || totals.tagBad > 0) {
        process.exitCode = 1;
    }
}

runMain(main());
