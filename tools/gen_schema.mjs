// Writes functions/_schema.sql from functions/_lib/schema.js (run: node tools/gen_schema.mjs)
import { writeFileSync } from "node:fs";
import { SCHEMA } from "../functions/_lib/schema.js";
writeFileSync(new URL("../functions/_schema.sql", import.meta.url), "-- Youth Activity Guide plans (D1). Generated from functions/_lib/schema.js; the API also creates these lazily.\n" + SCHEMA.map(s => s + ";").join("\n\n") + "\n");
