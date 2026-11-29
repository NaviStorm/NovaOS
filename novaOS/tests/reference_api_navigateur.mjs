/* Offline browser acceptance. Node built-ins and an already installed Chromium. */
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {once} from "node:events";
import {mkdtemp, rm} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {setTimeout as sleep} from "node:timers/promises";

const binary = process.env.CHROMIUM;
const tmp = process.env.NOVAOS_TMPDIR;
if (!binary || !tmp) throw Error("CHROMIUM et NOVAOS_TMPDIR requis");
const directory = fileURLToPath(new URL("../docs/api-publiques/reference/", import.meta.url));
const profile = await mkdtemp(path.join(tmp, "api-chromium-"));
const browser = spawn(binary, [
  "--headless", "--disable-background-networking", "--disable-component-update", "--no-first-run",
  "--no-default-browser-check", "--disable-sync", "--disable-extensions", "--remote-debugging-pipe",
  "--user-data-dir=" + profile, "about:blank"
], {stdio: ["ignore","ignore","ignore","pipe","pipe"]});
const done = once(browser,"exit");
let input = "", sequence = 0, session;
const calls = new Map(), remote = new Set(), failures = [];
function command(method, params = {}, sessionId) {
  const id = ++sequence;
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => { calls.delete(id); reject(Error("timeout " + method)); }, 12000);
    calls.set(id, reply => {
      clearTimeout(timeout);
      if (reply.error) reject(Error(JSON.stringify(reply.error)));
      else resolve(reply.result);
    });
    browser.stdio[3].write(JSON.stringify({id,method,params,sessionId}) + "\0");
  });
}
browser.stdio[4].setEncoding("utf8");
browser.stdio[4].on("data", chunk => {
  input += chunk;
  for (;;) {
    const p = input.indexOf("\0");
    if (p < 0) break;
    const msg = JSON.parse(input.slice(0,p));
    input = input.slice(p+1);
    if (msg.id) { calls.get(msg.id)?.(msg); calls.delete(msg.id); }
    if (msg.sessionId !== session) continue;
    if (msg.method === "Network.requestWillBeSent" && /^https?:/.test(msg.params.request.url))
      remote.add(msg.params.request.url);
    if (msg.method === "Runtime.exceptionThrown")
      failures.push(msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text);
  }
});
const run = (method, params) => command(method, params, session);
async function evaluate(expression) {
  const response = await run("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
  if (response.exceptionDetails) throw Error(response.exceptionDetails.exception?.description);
  return response.result.value;
}
async function expect(expression) {
  for (let i=0; i<100; i++) {
    if (await evaluate(expression)) return;
    await sleep(50);
  }
  throw Error("condition non satisfaite : " + expression);
}
const base = pathToFileURL(path.join(directory,"index.html")).href;
try {
  const {targetId} = await command("Target.createTarget",{url:"about:blank"});
  ({sessionId:session} = await command("Target.attachToTarget",{targetId,flatten:true}));
  await run("Network.enable");
  await run("Network.emulateNetworkConditions",{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await run("Runtime.enable");
  await run("Page.navigate",{url:base});
  await expect("document.getElementById('results')?.children.length === 48");
  const initial = await evaluate("NOVA_INDEX.entries.length");
  assert.ok(initial > 0);
  await evaluate("document.getElementById('next').click()");
  await expect("location.hash.includes('page=2') && !document.getElementById('previous').disabled");
  await evaluate("document.querySelector('#letters a[href*=\"letter=P\"]').click()");
  await expect("[...document.querySelectorAll('#results a')].every(a=>a.textContent.toUpperCase().startsWith('P'))");
  await evaluate("document.getElementById('reset').click()");
  const select = (key, value) => evaluate("(()=>{const el=document.getElementById("+JSON.stringify(key)+");el.value="+JSON.stringify(value)+"; el.dispatchEvent(new Event('change'));})()");
  const query = text => evaluate("(()=>{const el=document.getElementById('q');el.value="+JSON.stringify(text)+";el.dispatchEvent(new Event('input'));})()");
  for (const [k,v] of [["system","POSIX"],["component","POSIX.1"],["module","unistd.h"],["version","POSIX.1 · 2017"]]) {
    await select(k,v);
    await expect("new URLSearchParams(location.hash.slice(1)).get("+JSON.stringify(k)+")==="+JSON.stringify(v));
  }
  await query("posix.read");
  await select("domain","Storage and files");
  await expect("!document.getElementById('none').hidden");
  await select("domain","System, processes and source ABI");
  await expect("document.querySelector('#results a')?.textContent==='read'");
  await evaluate("document.querySelector('#results a').click()");
  await expect("document.getElementById('observation')?.selectedOptions[0]?.textContent.includes('2017') && document.getElementById('fields').innerText.includes('ssize_t read(')");
  await evaluate("document.getElementById('language').click()");
  await expect("document.documentElement.lang==='en' && document.getElementById('fields')?.innerText.includes('ssize_t read(')");
  await evaluate("document.getElementById('back').click()");
  await expect("document.getElementById('q').value==='posix.read' && document.getElementById('version').value.includes('2017')");
  await run("Page.navigate",{url:base+"#id=nova.process.self"});
  await expect("document.getElementById('fields')?.innerText.includes('fn current_process_id()') && document.getElementById('fields')?.innerText.includes('Obtenir le PID')");
  await run("Page.navigate",{url:base+"#id=node.fs.rmdir.option.recursive"});
  await expect("document.getElementById('fields')?.innerText.includes('25.0.0') && [...document.querySelectorAll('#fields a')].some(a=>a.textContent==='node.fs.rm')");
  await evaluate("document.getElementById('observation').value='2';document.getElementById('observation').dispatchEvent(new Event('change'))");
  await expect("document.getElementById('fields').innerText.includes('documentation-deprecation')");
  await run("Page.navigate",{url:base+"#id=api.inconnue"});
  await expect("document.getElementById('fields')?.innerText.includes('introuvable')");
  await run("Page.navigate",{url:base+"#q=%3Cimg%20onerror%3Dalert%281%29%3E"});
  await expect("!document.getElementById('none')?.hidden && !document.querySelector('#results img')");
  assert.deepEqual([...remote],[]);
  assert.deepEqual(failures,[]);
  console.log(JSON.stringify({browser:(await command("Browser.getVersion")).product,entries:initial,
    network:"offline",httpRequests:remote.size,javascriptErrors:failures.length,
    tested:["pagination","alphabet","search","system/component/module/domain/edition on one observation",
            "FR/EN deep link","return to filtered results","example","withdrawal/replacement",
            "historical edition","unknown ID","literal markup"]}));
} finally {
  if (browser.exitCode === null && !browser.signalCode) browser.kill("SIGTERM");
  await done;
  await rm(profile,{recursive:true,force:true,maxRetries:4,retryDelay:100});
}
