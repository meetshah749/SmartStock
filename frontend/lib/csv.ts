/** Escape text cells and neutralize spreadsheet formula execution on export. */
export function csvText(rows: (string | number | null)[][]): string {
  return rows.map(row => row.map(value => {
    if (typeof value === "number") return Number.isFinite(value) ? String(value) : "";
    let text = value ?? "";
    if (/^[\s\u0000-\u001f]*[=+\-@]/.test(text)) text = "'" + text;
    return `"${text.replaceAll('"', '""')}"`;
  }).join(",")).join("\r\n");
}

export function downloadCsv(filename: string, rows: (string | number | null)[][]) {
  const url = URL.createObjectURL(new Blob(["\ufeff", csvText(rows)], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
