import React, { useRef } from 'react'

const s = {
  zone: (drag) => ({
    border: `2px dashed ${drag ? '#38bdf8' : '#475569'}`,
    borderRadius: 12, padding: 32, textAlign: 'center', cursor: 'pointer',
    background: drag ? '#0f2744' : '#1e293b', transition: 'all .2s',
  }),
  label: { color: '#94a3b8', fontSize: 14 },
  btn: { marginTop: 12, padding: '8px 20px', background: '#2563eb', color: '#fff', border: 'none', borderRadius: 8, cursor: 'pointer', fontWeight: 600 },
}

export default function FileDropZone({ onFiles, multiple = true, label = 'วางไฟล์ Excel ที่นี่' }) {
  const [drag, setDrag] = React.useState(false)
  const ref = useRef()

  const handle = (files) => {
    const arr = Array.from(files).filter(f => f.name.match(/\.xlsx?$/i))
    if (arr.length) onFiles(arr)
  }

  return (
    <div
      style={s.zone(drag)}
      onDragOver={e => { e.preventDefault(); setDrag(true) }}
      onDragLeave={() => setDrag(false)}
      onDrop={e => { e.preventDefault(); setDrag(false); handle(e.dataTransfer.files) }}
      onClick={() => ref.current.click()}
    >
      <div style={{ fontSize: 36 }}>📂</div>
      <p style={s.label}>{label}</p>
      <button style={s.btn} onClick={e => { e.stopPropagation(); ref.current.click() }}>เลือกไฟล์</button>
      <input ref={ref} type="file" accept=".xlsx,.xls" multiple={multiple} style={{ display: 'none' }}
        onChange={e => handle(e.target.files)} />
    </div>
  )
}
