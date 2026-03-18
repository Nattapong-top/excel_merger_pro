import React, { useState } from 'react'
import FileDropZone from '../components/FileDropZone.jsx'

const s = {
  card: { background: '#1e293b', borderRadius: 12, padding: 24, marginBottom: 20 },
  title: { fontSize: 18, fontWeight: 700, marginBottom: 16, color: '#f1f5f9' },
  fileList: { listStyle: 'none', marginTop: 12 },
  fileItem: { display: 'flex', alignItems: 'center', gap: 8, padding: '6px 0', borderBottom: '1px solid #334155', fontSize: 14 },
  btn: (color) => ({ padding: '12px 32px', background: color, color: '#fff', border: 'none', borderRadius: 10, cursor: 'pointer', fontWeight: 700, fontSize: 16 }),
  status: (ok) => ({ marginTop: 12, padding: 12, borderRadius: 8, background: ok ? '#14532d' : '#7f1d1d', color: ok ? '#86efac' : '#fca5a5', fontSize: 14 }),
  remove: { cursor: 'pointer', color: '#ef4444', fontWeight: 700, marginLeft: 'auto' },
}

export default function MergePage() {
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState(null)

  const addFiles = (newFiles) => setFiles(prev => {
    const names = new Set(prev.map(f => f.name))
    return [...prev, ...newFiles.filter(f => !names.has(f.name))]
  })

  const remove = (name) => setFiles(prev => prev.filter(f => f.name !== name))

  const merge = async () => {
    if (!files.length) return
    setLoading(true); setStatus(null)
    try {
      const fd = new FormData()
      const sheetsMap = {}
      files.forEach(f => { fd.append('files', f); sheetsMap[f.name] = [] })
      fd.append('sheets', JSON.stringify(sheetsMap))

      const res = await fetch('/api/merge', { method: 'POST', body: fd })
      if (!res.ok) { const e = await res.json(); throw new Error(e.detail) }

      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a'); a.href = url; a.download = 'merged_result.xlsx'; a.click()
      setStatus({ ok: true, msg: 'รวมไฟล์สำเร็จ! ดาวน์โหลดอัตโนมัติ' })
    } catch (e) {
      setStatus({ ok: false, msg: e.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div style={s.card}>
        <div style={s.title}>📁 เพิ่มไฟล์ Excel ที่ต้องการรวม</div>
        <FileDropZone onFiles={addFiles} />
        {files.length > 0 && (
          <ul style={s.fileList}>
            {files.map(f => (
              <li key={f.name} style={s.fileItem}>
                <span>📄</span>
                <span>{f.name}</span>
                <span style={{ color: '#64748b', fontSize: 12 }}>({(f.size / 1024).toFixed(0)} KB)</span>
                <span style={s.remove} onClick={() => remove(f.name)}>✕</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <button style={s.btn('#16a34a')} onClick={merge} disabled={loading || !files.length}>
        {loading ? '⏳ กำลังรวมไฟล์...' : '🔀 เริ่มรวมไฟล์'}
      </button>

      {status && <div style={s.status(status.ok)}>{status.msg}</div>}
    </div>
  )
}
