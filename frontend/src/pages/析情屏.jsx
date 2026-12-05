import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const 区色 = { 甲区: "甲", 乙区: "乙" };

function 区徽({ 区号, 数 }) {
  if (!数) return null;
  return (
    <ul className="区徽对">
      {["甲区", "乙区"].map((区) => (
        <li key={区} className={`区徽 ${区色[区]}`}>
          <b>{数[区]?.正活 ?? 0}</b>
          <span>{区} 正格活</span>
        </li>
      ))}
    </ul>
  );
}

export default function 析情屏() {
  const [g, setG] = useState(null);
  const [错, set错] = useState("");
  const 刷 = () => api("/api/情概况").then(setG).catch((e) => set错(e.message));
  useEffect(() => { 刷(); }, []);
  const 跑 = async (path, body = {}) => {
    set错("");
    try {
      await api(path, { method: "POST", body: JSON.stringify(body) });
      await 刷();
    } catch (e) { set错(e.message); }
  };
  const [灌区, set灌区] = useState("甲区");
  return (
    <div className="卡">
      <p className="英雄">析钉</p>
      <p className="副">查询入池，正负缓存按区落格，寿期扫废，权威回填对拍；跨区串格禁红。</p>
      <div className="行">
        <button className="珀" onClick={() => 跑("/api/清场归零")}>清场归零</button>
        <select value={灌区} onChange={(e) => set灌区(e.target.value)}>
          <option value="甲区">甲区入口</option>
          <option value="乙区">乙区入口</option>
        </select>
        <button onClick={() => 跑("/api/灌一撮问询", { 区号: 灌区 })}>灌一撮问询</button>
        <button className="次" onClick={刷}>刷新</button>
      </div>
      {错 && <div className="错">{错}</div>}
      {g && (
        <>
          <ul className="徽">
            <li><b>{g.问询}</b><span>问询</span></li>
            <li><b>{g.正活}</b><span>正格活</span></li>
            <li><b>{g.负活}</b><span>负格活</span></li>
            <li><b>{g.命中}</b><span>命中账</span></li>
            <li><b>{g.权威开}</b><span>权威开</span></li>
            <li><b>{g.串格水位 ?? 0}</b><span>串格水位</span></li>
          </ul>
          <区徽 数={g.区} />
        </>
      )}
    </div>
  );
}
