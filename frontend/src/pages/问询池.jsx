import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const 池键 = "问询池-甲";

export default function 问询池() {
  const [rows, setRows] = useState([]);
  const [容, set容] = useState(null);
  const [拒, set拒] = useState([]);
  const [错, set错] = useState("");
  // 容量仪表与已用同刷同屏
  const 刷 = () =>
    Promise.all([
      api("/api/列表/问询池"),
      api(`/api/池容量?池键=${encodeURIComponent(池键)}`),
      api(`/api/池容拒样?池键=${encodeURIComponent(池键)}`),
    ])
      .then(([r, g, j]) => {
        setRows(r);
        set容(g);
        set拒(j.行 || []);
      })
      .catch((e) => set错(e.message));
  useEffect(() => { 刷(); }, []);
  const 跑 = async (path) => {
    set错("");
    try {
      await api(path, { method: "POST", body: JSON.stringify({ 池键 }) });
      await 刷();
    } catch (e) { set错(e.message); }
  };
  const cols = rows[0] ? Object.keys(rows[0]) : [];
  const 拒组 = 拒[0] ? Object.keys(拒[0]) : [];
  return (
    <div className="卡">
      <h2>问询池</h2>
      <div className="行">
        <button className="次" onClick={刷}>刷新</button>
        <button onClick={() => 跑("/api/池容灌内")}>容内灌一发</button>
        <button className="珀" onClick={() => 跑("/api/池容第九发")}>第九发</button>
        <button className="次" onClick={() => 跑("/api/池容回落")}>回落一发</button>
      </div>
      {错 && <div className="错">{错}</div>}
      {容 && (
        <ul className="徽">
          <li><b>{容.上限}</b><span>池容上限</span></li>
          <li><b>{容.已用}</b><span>已用</span></li>
          <li><b>{容.余量}</b><span>余量</span></li>
          <li><b>{容.满 ? "满" : "未满"}</b><span>满格</span></li>
          <li><b>{容.钉中已用 == null ? "—" : 容.钉中已用}</b><span>钉中已用</span></li>
        </ul>
      )}
      <table>
        <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>{cols.map((c) => <td key={c}>{String(r[c])}</td>)}</tr>
          ))}
        </tbody>
      </table>
      {拒.length > 0 && (
        <div className="拒样">
          <h3>超容拒行样张（可回翻）</h3>
          <table>
            <thead><tr>{拒组.map((c) => <th key={c}>{c}</th>)}</tr></thead>
            <tbody>
              {拒.map((r, i) => (
                <tr key={i}>{拒组.map((c) => <td key={c}>{String(r[c])}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
