import React, { useState } from 'react'
import MergePage from './pages/MergePage.jsx'
import VlookupPage from './pages/VlookupPage.jsx'

const styles = {
  header: { background: '#1e293b', padding: '16px 32px', display: 'flex', alignItems: 'center', gap: 24, borderBottom: '1px solid #334155' },
  logo: { fontSize: 20, fontWeight: 700, color: '#38bdf8' },
  tab: (active) => ({
    padding: '8px 20px', borderRadius: 8, cursor: 'pointer', fontWeight: 600, fontSize: 14,
    background: active ? '#2563eb' : 'transparent',
    color: active ? '#fff' : '#94a3b8',
    border: 'none',
  }),
  main: { maxWidth: 900, margin: '32px auto', padding: '0 16px' },
}

export default function App() {
  const [tab, setTab] = useState('merge')
  return (
    <div>
      <header style={styles.header}>
        <span style={styles.logo}>📊 Excel Merger Pro</span>
        <button style={styles.tab(tab === 'merge')} onClick={() => setTab('merge')}>รวมไฟล์ (Merge)</button>
        <button style={styles.tab(tab === 'vlookup')} onClick={() => setTab('vlookup')}>VLOOKUP</button>
      </header>
      <main style={styles.main}>
        {tab === 'merge' ? <MergePage /> : <VlookupPage />}
      </main>
    </div>
  )
}
