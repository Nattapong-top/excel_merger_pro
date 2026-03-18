import React, { useState } from 'react'
import FileDropZone from '../components/FileDropZone.jsx'

const s = {
  card: { background: '#1e293b', borderRadius: 12, padding: 24, marginBottom: 20 },
  title: { fontSize: 18, fontWeight: 700, marginBottom: 16, color: '#f1f5f9' },
  row: { display: 'flex', gap: 12, alignItems: 'center', marginBottom: 12, flexWrap: 'wrap' },
  label: { color: '#94a3b8', fontSize: 13, minWidth: 180 },
  select: { flex: 1, padding: '8px 12px', background: '#0f172a', color: '#e2e8f0', border: '1px solid #475569', borderRadius: 8, fontSize: 14 },
  btn: (color) => ({ padding: '12px 32px', background: color, color: '#fff', border: 'none', borderRadius: 10, cursor: 'pointer', fontWeight: 700, fontSize: 16 }),
  status: (ok) => ({ marginTop: 12, padding: 12, borderRadius: 8, background: ok ? '#14532d' : '#7f1d1d', color: ok ? '#86efac' : '#fca5a5', fontSize: 14 }),
  section: { fontSize: 13, fontWeight: 700, color: '#38bdf8', marginBottom: 8, marginTop: 4 },
  checkGrid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 8, marginTop: 8 },
  check: { display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, cursor: 'pointer' },
}

async function fetchSheets(file) {
  const fd = new FormData(); fd.append('file', file)
  const res = await fetch('/api/sheets', { method: 'POST', body: fd })
  const data = await res.json()
  return data.sheets || []
}

async function fetchColumns(file, sheet) {
  const fd = new FormData(); fd.append('file', file); fd.append('sheet', sheet)
  const res = await fetch('/api/columns', { method: 'POST', body: fd })
  const data = await res.json()
  return data.columns || []
}

export default function VlookupPage() {
  const [mainFile, setMainFile] = useState(null)
  const [mainSheets, setMainSheets] = useState([])
  const [mainSheet, setMainSheet] = useState('')
  const [mainCols, setMainCols] = useState([])

  const [lookupFile, setLookupFile] = useState(null)
  const [lookupSheets, setLookupSheets] = useState([])
  const [lookupSheet, setLookupSheet] = useState('')
  const [lookupCols, setLookupCols] = useState([])

  const [mainKey, setMainKey] = useState('')
  const [lookupKey, setLookupKey] = useState('')
  const [returnCols, setReturnCols] = useState([])
  const [notFound, setNotFound] = useState('')

  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState(null)

  const onMainFile = async ([f]) => {
    setMainFile(f); setMainCols([]); setMainSheet('')
    const sheets = await fetchSheets(f)
    setMainSheets(sheets)
    if (sheets[0]) { setMainSheet(sheets[0]); loadMainCols(f, sheets[0]) }
  }

  const loadMainCols = async (f, sheet) => {
    const cols = await fetchColumns(f || mainFile, sheet)
    setMainCols(cols); setMainKey(cols[0] || '')
  }

  const onLookupFile = async ([f]) => {
    setLookupFile(f); setLookupCols([]); setLookupSheet('')
    const sheets = await fetchSheets(f)
    setLookupSheets(sheets)
    if (sheets[0]) { setLookupSheet(sheets[0]); loadLookupCols(f, sheets[0]) }
  }

  const loadLookupCols = async (f, sheet) => {
    const cols = await fetchColumns(f || lookupFile, sheet)
    setLookupCols(cols); setLookupKey(cols[0] || ''); setReturnCols([])
  }

  const toggleReturn = (col) => setReturnCols(prev =>
    prev.includes(col) ? prev.filter(c => c !== col) : [...prev, col]
  )

  const run = async () => {
    if (!mainFile || !lookupFile || !mainKey || !lookupKey || !returnCols.length) {
      setStatus({ ok: false, msg: 'กรุณากรอกข้อมูลให้ครบ' }); return
    }
    setLoading(true); setStatus(null)
    try {
      const fd = new FormData()
      fd.append('main_file', mainFile)
      fd.append('main_sheet', mainSheet)
      fd.append('lookup_file', lookupFile)
      fd.append('lookup_sheet', lookupSheet)
      fd.append('lookup_key_columns', JSON.stringify([mainKey]))
      fd.append('lookup_table_key_columns', JSON.stringify([lookupKey]))
      fd.append('return_columns', JSON.stringify(returnCols))
      if (notFound) fd.append('not_found_value', notFound)

      const res = await fetch('/api/vlookup', { method: 'POST', body: fd })
      if (!res.ok) { const e = await res.json(); throw new Error(e.detail) }

      const stats = res.headers.get('X-Stats') || ''
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a'); a.href = url; a.download = 'vlookup_result.xlsx'; a.click()
      setStatus({ ok: true, msg: `VLOOKUP สำเร็จ! ${stats}` })
    } catch (e) {
      setStatus({ ok: false, msg: e.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      {/* Main File */}
      <div style={s.card}>
        <div style={s.title}>1. ไฟล์หลัก (Main File)</div>
        <FileDropZone onFiles={onMainFile} multiple={false} label="วางไฟล์หลักที่นี่" />
        {mainSheets.length > 0 && (
          <div style={{ ...s.row, marginTop: 12 }}>
            <span style={s.label}>Sheet:</span>
            <select style={s.select} value={mainSheet}
              onChange={e => { setMainSheet(e.target.value); loadMainCols(mainFile, e.target.value) }}>
              {mainSheets.map(s => <option key={s}>{s}</option>)}
            </select>
          </div>
        )}
        {mainCols.length > 0 && (
          <div style={s.row}>
            <span style={s.label}>Lookup Key Column:</span>
            <select style={s.select} value={mainKey} onChange={e => setMainKey(e.target.value)}>
              {mainCols.map(c => <option key={c}>{c}</option>)}
            </select>
          </div>
        )}
      </div>

      {/* Lookup File */}
      <div style={s.card}>
        <div style={s.title}>2. ไฟล์ Lookup Table</div>
        <FileDropZone onFiles={onLookupFile} multiple={false} label="วางไฟล์ lookup ที่นี่" />
        {lookupSheets.length > 0 && (
          <div style={{ ...s.row, marginTop: 12 }}>
            <span style={s.label}>Sheet:</span>
            <select style={s.select} value={lookupSheet}
              onChange={e => { setLookupSheet(e.target.value); loadLookupCols(lookupFile, e.target.value) }}>
              {lookupSheets.map(s => <option key={s}>{s}</option>)}
            </select>
          </div>
        )}
        {lookupCols.length > 0 && (
          <>
            <div style={s.row}>
              <span style={s.label}>Key Column (จับคู่กับไฟล์หลัก):</span>
              <select style={s.select} value={lookupKey} onChange={e => setLookupKey(e.target.value)}>
                {lookupCols.map(c => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div style={s.section}>Return Columns (เลือกคอลัมน์ที่ต้องการดึงมา):</div>
            <div style={s.checkGrid}>
              {lookupCols.map(col => (
                <label key={col} style={s.check}>
                  <input type="checkbox" checked={returnCols.includes(col)} onChange={() => toggleReturn(col)} />
                  {col}
                </label>
              ))}
            </div>
          </>
        )}
      </div>

      {/* Options */}
      <div style={s.card}>
        <div style={s.title}>3. ตั้งค่าเพิ่มเติม</div>
        <div style={s.row}>
          <span style={s.label}>ค่าเมื่อไม่เจอข้อมูล:</span>
          <input style={{ ...s.select, flex: 'none', width: 200 }} placeholder="ว่าง (null)" value={notFound}
            onChange={e => setNotFound(e.target.value)} />
        </div>
      </div>

      <button style={s.btn('#7c3aed')} onClick={run} disabled={loading}>
        {loading ? '⏳ กำลังทำ VLOOKUP...' : '🔍 เริ่ม VLOOKUP'}
      </button>

      {status && <div style={s.status(status.ok)}>{status.msg}</div>}
    </div>
  )
}
