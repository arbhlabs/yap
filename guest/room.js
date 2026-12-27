"use strict";
const el = id => document.getElementById(id);
const say = text => { el("feedback").textContent = text; };
const newId = () => crypto.randomUUID ? crypto.randomUUID() :
  "id-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 12);
const RELAY = "wss://vibelobby-relay.steep-thunder-6d3a.workers.dev";
const people = new Map();
let socket, timeout, joined = false;
function showPeople() {
  const names = [...people.values()];
  el("people").textContent = names.length ? "Connected · " + names.join(", ") : "Connected";
}
function append(owner, type, text) {
  const box = el("feed");
  const follow = box.scrollHeight - box.scrollTop - box.clientHeight < 60;
  const row = document.createElement("article");
  const who = document.createElement("strong");
  who.textContent = owner + " · " + type;
  const body = document.createElement("p");
  body.textContent = text;
  row.append(who, body);
  box.append(row);
  if (box.children.length > 200) box.firstChild.remove();
  if (follow) box.scrollTop = box.scrollHeight;
}
function note(n) {
  append(n.owner, {prompt:"Team task", thought:"Update", reply:"Result"}[n.kind] || "Update", n.text);
}
function leave(reason) {
  clearTimeout(timeout);
  const old = socket;
  socket = null;
  old?.close();
  joined = false;
  people.clear();
  el("room").hidden = true;
  el("join").hidden = false;
  el("connect").disabled = false;
  el("status").textContent = "Guest access";
  el("feed").replaceChildren();
  el("message").value = "";
  el("kind").value = "chat";
  el("kind").onchange();
  say(reason);
}
el("leave").onclick = () => leave("You left the room.");
el("new").onclick = () => {
  el("code").value = "VIBE-" + newId().slice(0,8).toUpperCase();
  if (el("name").value.trim()) el("join").requestSubmit();
  else { say("Enter your name, then click Join room."); el("name").focus(); }
};
el("copy").onclick = async () => {
  try { await navigator.clipboard.writeText(el("roomCode").textContent); say("Copied."); }
  catch { say("Select and copy the room code above."); }
};
el("kind").onchange = () => {
  const mode = el("kind").value;
  el("hint").textContent = {chat:"Chat goes to people. Never paste passwords or access codes here.", task:"This can start work on agents with autopilot enabled. Shared tasks are saved in the room.",reply:"Share a result from Freebuff. Remove any private information first."}[mode];
  el("message").placeholder = {chat:"Message your friend",task:"Ask the team’s agents",reply:"Paste a result"}[mode];
};
el("join").onsubmit = event => {
  event.preventDefault();
  const code = el("code").value.trim().toUpperCase();
  const name = el("name").value.trim();
  if (!name) return say("Enter your name first.");
  if (!/^[A-Z0-9_-]{1,48}$/.test(code)) return say("Enter your name and a valid room code.");
  el("connect").disabled = true;
  say("Connecting…");
  const ws = new WebSocket(RELAY + "/ws/" + code);
  socket = ws;
  timeout = setTimeout(() => leave("Connection timed out. Try again."), 12000);
  ws.onopen = () => {
    if (socket === ws) ws.send(JSON.stringify({type:"join",player:{id:newId(),name,agent:"custom",status:"idle"}}));
  };
  ws.onclose = () => { if (socket === ws) leave("Disconnected. Join again to reconnect."); };
  ws.onmessage = event => {
    if (socket !== ws) return;
    let m;
    try { m = JSON.parse(event.data); } catch { return leave("Unexpected response. Try again."); }
    if (m.type === "snapshot") {
      clearTimeout(timeout);
      joined = true;
      el("roomCode").textContent = code;
      el("status").textContent = "Connected";
      el("room").hidden = false;
      el("join").hidden = true;
      say("");
      for (const p of m.state.players) people.set(p.id,p.name);
      for (const n of m.state.agentFeed || []) note(n);
      el("feed").scrollTop = el("feed").scrollHeight;
    } else if (m.type === "join") people.set(m.player.id,m.player.name);
    else if (m.type === "leave") people.delete(m.playerId);
    else if (m.type === "chat") append(people.get(m.playerId) || "Guest","Chat",m.text);
    else if (m.type === "agent_note") note(m.note);
    showPeople();
  };
};
el("send").onsubmit = event => {
  event.preventDefault();
  const text = el("message").value.trim();
  if (!text || !joined || socket?.readyState !== 1) return;
  const kind = el("kind").value;
  const id = newId();
  const msg = kind === "task" ? {type:"team_prompt", id, text} :
    kind === "reply" ? {type:"agent_note", note:{kind,id,text,owner:el("name").value,from:id,createdAt:Date.now()}} :
    {type:"chat",text};
  socket.send(JSON.stringify(msg));
  el("message").value = "";
  el("kind").value = "chat";
  el("kind").onchange();
};
