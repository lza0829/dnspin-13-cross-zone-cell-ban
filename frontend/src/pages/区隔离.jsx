import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const 区色 = { 甲区: "甲", 乙区: "乙" };

export default function 区隔离() {
  const [目录, set目录] = useState([]);
  const [证, set证] = useState([]);
  const [错, set错] = useState("");
  const [好, set好] = useState("");
  const [入口区号, set入口区号] = useState("甲区");
  const [格号, set格号] = useState("正-乙-svc.local");
  const [应答摘要, set应答摘要] = useState("串来的应答");

  const 刷 = async () => {
    set目录(await api("/api/区目录"));
    set证(await api("/api/禁证表"));
  };
  useEffect(() => { 刷().catch((e) => set错(e.message)); }, []);

  const 改 = async () => {
    set错(""); set好("");
    try {
      const r = await api("/api/改格", {
        method: "POST",
        body: JSON.stringify({ 入口区号, 格号, 应答摘要 }),
      });
      set好(`${入口区号} 改 ${格号} 绿（改计数 ${r.改计数}）`);
      await 刷();
    } catch (e) { set错(e.message); await 刷(); }
  };

  const 点验 = async () => {
    set错(""); set好("");
    try {
      await api("/api/点验");
      set好("点验已跑：跨区红 → 本区绿 → 砍半 → 邻票禁串");
    } catch (e) { set错(e.message); }
  };

  return (
    <div className="卡">
      <h2>区隔离 · 跨区串格禁</h2>
      <p className="副">外区入口碰本区声明格必红；禁证四号齐全，落点只留一处。</p>
      <div className="行">
        <select value={入口区号} onChange={(e) => set入口区号(e.target.value)}>
          <option value="甲区">甲区入口</option>
          <option value="乙区">乙区入口</option>
        </select>
        <select value={格号} onChange={(e) => set格号(e.target.value)}>
          <option value="正-甲-svc.local">甲格 正-甲-svc.local</option>
          <option value="正-乙-svc.local">乙格 正-乙-svc.local</option>
        </select>
        <input value={应答摘要} onChange={(e) => set应答摘要(e.target.value)} />
        <button className="珀" onClick={改}>改格</button>
        <button className="次" onClick={点验}>点验</button>
        <button className="次" onClick={() => 刷().catch((e) => set错(e.message))}>刷新</button>
      </div>
      {错 && <div className="错">{错}</div>}
      {好 && <div className="好">{好}</div>}

      <h3>区目录</h3>
      <table>
        <thead>
          <tr><th>区号</th><th>格号</th><th>名键</th><th>态</th><th>禁证号</th></tr>
        </thead>
        <tbody>
          {目录.map((r, i) => (
            <tr key={i} className={区色[r.区号] || ""}>
              <td>{r.区号}</td><td>{r.格号}</td><td>{r.名键}</td><td>{r.态}</td>
              <td><code>{r.禁证号 || "—"}</code></td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>禁证表</h3>
      <table>
        <thead>
          <tr><th>证号</th><th>本区号</th><th>外区号</th><th>格号</th><th>落点</th><th>串禁号</th></tr>
        </thead>
        <tbody>
          {证.map((r, i) => (
            <tr key={i} className={区色[r.本区号] || ""}>
              <td><code>{r.证号}</code></td><td>{r.本区号}</td><td>{r.外区号}</td>
              <td>{r.格号}</td><td>{r.落点}</td><td><code>{r.串禁号}</code></td>
            </tr>
          ))}
        </tbody>
      </table>
      {!证.length && <p className="空">暂无禁证</p>}
    </div>
  );
}
