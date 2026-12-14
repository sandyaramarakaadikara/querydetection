import { Hash, AlertCircle } from 'lucide-react'

export default function TokenResult({ tokens }) {
  if (!tokens || tokens.length === 0) {
    return (
      <div className="card">
        <div className="card-header"><span className="label"><Hash size={16}/> Token</span></div>
        <div className="card-body"><div className="empty-state"><AlertCircle size={32}/><p>Belum ada token</p></div></div>
      </div>
    )
  }

  const counts = Object.entries(tokens.reduce((acc, t) => ({ ...acc, [t.type]: (acc[t.type] || 0) + 1 }), {}))
    .sort((a, b) => b[1] - a[1])
  const errors = tokens.filter(t => t.type === 'ERROR')

  return (
    <div className="card">
      <div className="card-header">
        <span className="label"><Hash size={16}/> Hasil Token</span>
        <span className="badge badge-keyword">{tokens.length} token</span>
      </div>
      <div className="card-body" style={{display:'flex',flexWrap:'wrap',gap:6}}>
        {counts.map(([type, n]) => (
          <span key={type} className={`badge badge-${type.toLowerCase()}`}>{type}: {n}</span>
        ))}
      </div>
      {errors.length > 0 && (
        <div className="card-body" role="alert" style={{color:'#b91c1c',fontSize:'0.8rem',paddingTop:0}}>
          {errors.map((t, i) => (
            <div key={i}>Karakter tidak dikenal '{t.value}' di baris {t.line} kolom {t.column}</div>
          ))}
        </div>
      )}
      <div className="card-body" style={{padding:0,maxHeight:320,overflowY:'auto'}}>
        <table className="token-table">
          <thead><tr><th>Token</th><th>Tipe</th><th>Baris</th><th>Kolom</th></tr></thead>
          <tbody>
            {tokens.map((t, i) => (
              <tr key={i}>
                <td><code className={`token-val tok-${t.type.toLowerCase()}`}>{t.value}</code></td>
                <td><span className={`badge badge-${t.type.toLowerCase()}`}>{t.type}</span></td>
                <td style={{color:'var(--text-muted)',fontSize:'0.7rem'}}>{t.line}</td>
                <td style={{color:'var(--text-muted)',fontSize:'0.7rem'}}>{t.column}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
