// Only public instrument fields and synchronization metadata enter this database.
// No cookies, tokens, users, portfolios, or provider credentials are accepted.
export interface MarketRecord {
  instrument_id: string;
  symbol: string;
  company_name: string;
  exchange: string;
  sector: string;
  listing_exchanges?: string[];
  price?: number;
  currency?: string;
  change_percent?: number;
  data_status?: string;
  timestamp?: string;
  source?: string;
}
export interface MarketPage {
  records: MarketRecord[];
  next_cursor: string | null;
  total: number;
  directory_version: string;
}
export type SavedPage = MarketPage & { savedAt: number; key: string; syncVersion?: string; syncSequence?: number };
const FIELDS: (keyof MarketRecord)[] = ["instrument_id", "symbol", "company_name", "exchange", "sector", "listing_exchanges", "price", "currency", "change_percent", "data_status", "timestamp", "source"];
export function cleanRecord(record: MarketRecord): MarketRecord {
  return Object.fromEntries(FIELDS.filter(key => record[key] !== undefined).map(key => [key, record[key]])) as unknown as MarketRecord;
}
export function validPage(value: unknown): value is MarketPage {
  if (!value || typeof value !== "object") return false;
  const page = value as MarketPage;
  return Array.isArray(page.records) && page.records.length <= 50 && page.records.every(row =>
    row && typeof row.instrument_id === "string" && typeof row.symbol === "string" &&
    typeof row.company_name === "string" && typeof row.exchange === "string" && typeof row.sector === "string" &&
    (row.price === undefined || typeof row.price === "number" && Number.isFinite(row.price) && row.price > 0) &&
    (row.change_percent === undefined || row.change_percent === null || typeof row.change_percent === "number" && Number.isFinite(row.change_percent)) &&
    (row.listing_exchanges === undefined || Array.isArray(row.listing_exchanges) && row.listing_exchanges.every(value => typeof value === "string")) &&
    (row.timestamp === undefined || typeof row.timestamp === "string" && Number.isFinite(Date.parse(row.timestamp)))
  ) && Number.isSafeInteger(page.total) && typeof page.directory_version === "string" && (page.next_cursor === null || typeof page.next_cursor === "string");
}
let connection: Promise<IDBDatabase | null> | undefined;
function database(): Promise<IDBDatabase | null> {
  if (connection) return connection;
  connection = new Promise(resolve => {
    try {
      const request = indexedDB.open("smartstock-market", 2);
      request.onupgradeneeded = () => {
        // Market cache migrations may discard reconstructible data. Never touch auth storage.
        const db = request.result;
        if (db.objectStoreNames.contains("pages")) db.deleteObjectStore("pages");
        if (db.objectStoreNames.contains("records")) db.deleteObjectStore("records");
        db.createObjectStore("pages", { keyPath: "key" }).createIndex("savedAt", "savedAt");
        db.createObjectStore("records", { keyPath: "instrument_id" });
      };
      request.onsuccess = () => {
        const db = request.result;
        db.onversionchange = () => { db.close(); connection = undefined; };
        resolve(db);
      };
      request.onerror = request.onblocked = () => { connection = undefined; resolve(null); };
    } catch { connection = undefined; resolve(null); }
  });
  return connection;
}
export async function readPage(key: string): Promise<SavedPage | null> {
  const db = await database();
  if (!db) return null;
  return new Promise(resolve => {
    try {
      const tx = db.transaction(["pages", "records"]);
      const request = tx.objectStore("pages").get(key);
      request.onsuccess = () => {
        const page = request.result;
        if (!page || !Array.isArray(page.ids) || page.ids.length > 50 || !page.ids.every((id: unknown) => typeof id === "string") || !Number.isFinite(page.savedAt) || Date.now() - page.savedAt > 7 * 86400000) { resolve(null); return; }
        const records: MarketRecord[] = [];
        for (const id of page.ids) {
          const record = tx.objectStore("records").get(id);
          record.onsuccess = () => { if (record.result) records.push(record.result); };
        }
        tx.oncomplete = () => {
          const hydrated = { ...page, records: page.ids.map((id: string) => records.find(row => row.instrument_id === id)) };
          resolve(validPage(hydrated) ? hydrated as SavedPage : null);
        };
      };
      request.onerror = () => resolve(null);
      tx.onerror = tx.onabort = () => resolve(null);
    } catch { resolve(null); }
  });
}
export async function writePages(pages: SavedPage[]) {
  const db = await database();
  if (!db) return;
  await new Promise<void>(resolve => {
    try {
      const tx = db.transaction(["pages", "records"], "readwrite");
      const store = tx.objectStore("pages");
      for (const page of pages) {
        const { records, ...metadata } = page;
        store.put({ ...metadata, ids: records.map(row => row.instrument_id) });
        for (const record of records) tx.objectStore("records").put(cleanRecord(record));
      }
      const request = store.index("savedAt").openCursor(null, "prev");
      let count = 0;
      request.onsuccess = () => {
        const cursor = request.result;
        if (!cursor) return;
        // <=100 page memberships; records stored once by stable instrument ID.
        if (++count > 100 || Date.now() - cursor.value.savedAt > 7 * 86400000) cursor.delete();
        cursor.continue();
      };
      // The curated directory bounds normal use to 136 records. Also bound stale
      // entities after future directory migrations; missing entities are cache misses.
      const recordCursor = tx.objectStore("records").openCursor();
      let recordCount = 0;
      recordCursor.onsuccess = () => {
        const cursor = recordCursor.result;
        if (!cursor) return;
        if (++recordCount > 500) cursor.delete();
        cursor.continue();
      };
      tx.oncomplete = tx.onerror = tx.onabort = () => resolve();
    } catch { resolve(); }
  });
}
