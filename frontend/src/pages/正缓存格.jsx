import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const 区色 = { 甲区: "甲", 乙区: "乙" };

function 分区表({ rows, 名 }) {
  const 组 = {};
  for (const r of rows) {
    const 区 = r.区号 || "未分区";
    (组[区] = 组[区] || []).push(r);
  }
  const 区序 = Object.keys(组).sort();
  return (
    <div className="区对">
      {区序.map((区) => {
        const rs = 组[区];
        const cols = rs[0] ? Object.keys(rs[0]) : [];
        return (
          <div className={`区表 ${区色[区] || "未"}`} key={区}>
            <h3 className={区色[区] || "未"}>{区}</h3>
            <table>
              <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
              <tbody>
                {rs.map((r, i) => (
                  <tr key={i}>
                    {cols.map((c) => <td key={c}>{String(r[c])}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
            {!rs.length && <p className="空">无{名}</p>}
          </div>
        );
      })}
      {!区序.length && <p className="空">暂无{名}</p>}
    </div>
  );
}

export default function 正缓存格() {
  const [rows, setRows] = useState([]);
  const [错, set错] = useState("");
  const 刷 = () => api("/api/列表/正缓存格").then(setRows).catch((e) => set错(e.message));
  useEffect(() => { 刷(); }, []);
  return (
    <div className="卡">
      <h2>正缓存格 · 按区拆表</h2>
      <div className="行"><button className="次" onClick={刷}>刷新</button></div>
      {错 && <div className="错">{错}</div>}
      <分区表 rows={rows} 名="正格" />
    </div>
  );
}
