import * as zebar from 'https://esm.sh/zebar@3.0';

// The same blocks and texts as i3status, see config/app/i3status/config.
// The drives shown, in this order.
const DRIVES = ['C:', 'E:', 'G:'];
const GIB = 1024 ** 3;
// The volume icon, its tooltip is the name of the device and the level, or that it is muted.
const VOLUME = /: (\d+%|muted)$/i;
// The order of the tray icons, matched against their tooltip, any other icon goes first.
const TRAY_ORDER = [
  /Epic Games/,
  /OBS/,
  /LocalSend/,
  /Discord/,
  /Steam/,
  /Bluetooth/,
  /Windows Security/,
  /QuickLook/,
  /Free Download Manager/,
  /MarkerOn/,
  /Flameshot/,
  /GOG Galaxy/,
  /Zebar/,
  /\.ahk/,
  /Libre Hardware Monitor/,
  /Terminal/,
  /Safely Remove/,
  VOLUME,
];
// The tray icons the bar does not show.
const TRAY_HIDDEN = [/QuickLook/, /Windows Security/, /YASB/, /Ubuntu|WSL|Remote Desktop/];
// How often every tray icon is asked if its app is still there.
const TRAY_CHECK_MS = 3000;
// The ones of Windows are not asked, they never quit and Safely Remove loses its tooltip when it is.
const TRAY_UNCHECKED = [/Safely Remove/, VOLUME];
// These icons open nothing with the clicks Zebar sends, so their window is opened here.
const TRAY_WINDOWS = [
  [/Epic Games/, 'explorer.exe', ['com.epicgames.launcher://store']],
  [/Steam/, 'explorer.exe', ['steam://open/main']],
  [/Bluetooth/, 'explorer.exe', ['ms-settings:bluetooth']],
  [/Windows Security/, 'explorer.exe', ['windowsdefender:']],
  // It runs as administrator, see config/app/librehardwaremonitor/tray.py.
  [/Libre Hardware Monitor/, 'schtasks.exe', ['/run', '/tn', 'LibreHardwareMonitorTray']],
  [VOLUME, 'explorer.exe', ['ms-settings:sound']],
];

const DESKTOP_CHECK_MS = 300;

const providers = zebar.createProviderGroup({
  battery: { type: 'battery' },
  cpu: { type: 'cpu' },
  date: { type: 'date' },
  disk: { type: 'disk' },
  komorebi: { type: 'komorebi' },
  memory: { type: 'memory' },
  network: { type: 'network' },
  systray: { type: 'systray' },
});

function element(tag, text, className, onClick) {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  if (onClick) node.addEventListener('click', onClick);
  return node;
}

function block(text, className = '') {
  return element('span', text, `block ${className}`);
}

function gib(bytes) {
  return `${(bytes / GIB).toFixed(1)} GiB`;
}

// Only the workspaces in use and the focused one, as in i3.
function renderWorkspaces({ komorebi }) {
  if (!komorebi) return [];
  return komorebi.currentWorkspaces.flatMap((workspace, index) => {
    const focused = workspace.name === komorebi.focusedWorkspace.name;
    const used =
      workspace.tilingContainers.length > 0 ||
      workspace.floatingWindows.length > 0 ||
      workspace.monocleContainer ||
      workspace.maximizedWindow;
    if (!focused && !used) return [];
    return element('button', workspace.name, focused ? 'workspace focused' : 'workspace', () =>
      zebar.shellExec('komorebic.exe', ['focus-workspace', String(index)]),
    );
  });
}

function position(icon) {
  return TRAY_ORDER.findIndex(pattern => pattern.test(icon.tooltip));
}

async function open(systray, icon) {
  const window = TRAY_WINDOWS.find(([pattern]) => pattern.test(icon.tooltip));
  if (window) return zebar.shellExec(window[1], window[2]);
  // The same messages a real double click sends, some apps only open with the second one.
  await systray.onLeftClick(icon.id);
  // Its menu closes with a second click.
  if (/Safely Remove/.test(icon.tooltip)) return;
  await systray.onLeftDoubleClick(icon.id);
}

// An app that quits without telling Zebar leaves its icon behind, only a message to it fails then. The ones
// that never answered stay, some take no messages at all.
const answered = new Set();
const gone = new Set();

async function checkTray() {
  const systray = providers.outputMap.systray;
  if (!systray) return;
  for (const icon of systray.icons) {
    if (TRAY_UNCHECKED.some(pattern => pattern.test(icon.tooltip))) continue;
    try {
      // The pointer leaving it, which changes nothing in an app.
      await systray.onHoverLeave(icon.id);
      answered.add(icon.id);
      gone.delete(icon.id);
    } catch {
      if (answered.has(icon.id)) gone.add(icon.id);
    }
  }
  render();
}

function renderTray({ systray }) {
  if (!systray) return [];
  return systray.icons
    .filter(icon => !gone.has(icon.id) && !TRAY_HIDDEN.some(pattern => pattern.test(icon.tooltip)))
    .sort((a, b) => position(a) - position(b))
    .map(icon => {
      const image = element('img', '', '', () => open(systray, icon));
      image.src = icon.iconUrl;
      image.title = icon.tooltip;
      image.dataset.id = icon.id;
      image.addEventListener('contextmenu', event => {
        event.preventDefault();
        systray.onRightClick(icon.id);
      });
      return image;
    });
}

function renderNetwork({ network }) {
  if (!network) return [];
  const connection = network.defaultInterface;
  if (!connection) return [block('E: down', 'bad')];
  if (connection.type === 'wifi') {
    const gateway = network.defaultGateway;
    return [block(`W: (${gateway?.signalStrength}% at ${gateway?.ssid})`, 'good')];
  }
  return [block(`E: ${Math.round(connection.transmitSpeed / 1e6)} Mbit/s`, 'good')];
}

function renderBattery({ battery }) {
  if (!battery) return [];
  return [block(`${battery.state} ${Math.round(battery.chargePercent)}%`)];
}

function renderDisks({ disk }) {
  if (!disk) return [];
  return DRIVES.flatMap(name => {
    const drive = disk.disks.find(found => found.mountPoint.startsWith(name));
    return drive ? [block(`${name} ${gib(drive.availableSpace.bytes)}`)] : [];
  });
}

function renderCpu({ cpu }) {
  if (!cpu) return [];
  return [block(`CPU: ${String(Math.round(cpu.usage)).padStart(2, '0')}%`)];
}

function renderMemory({ memory }) {
  if (!memory) return [];
  const available = memory.totalMemory - memory.usedMemory;
  return [block(`RAM: ${gib(available)}`, available < GIB ? 'degraded' : '')];
}

function renderClock() {
  const now = new Date();
  const time = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
  // sv-SE writes a date as YYYY-MM-DD.
  return [block(`${now.toLocaleDateString('sv-SE')} ${time}`)];
}

// Replaces the content only when it differs, a click is lost if its node is replaced under it.
function update(id, nodes) {
  const parent = document.getElementById(id);
  const current = parent.children;
  const same = current.length === nodes.length && nodes.every((node, i) => node.isEqualNode(current[i]));
  if (!same) parent.replaceChildren(...nodes);
}

// An icon that redraws itself, as the one of Task Manager, changes only its own image, replacing them all makes
// the tray blink.
function updateTray(nodes) {
  const parent = document.getElementById('tray');
  const current = [...parent.children];
  const kept = nodes.map(node => {
    const old = current.find(found => found.dataset.id === node.dataset.id);
    if (!old) return node;
    if (old.src !== node.src) old.src = node.src;
    if (old.title !== node.title) old.title = node.title;
    return old;
  });
  const same = current.length === kept.length && kept.every((node, i) => node === current[i]);
  if (!same) parent.replaceChildren(...kept);
}

function render() {
  const output = providers.outputMap;
  update('workspaces', renderWorkspaces(output));
  update('status', [
    ...renderNetwork(output),
    ...renderBattery(output),
    ...renderDisks(output),
    ...renderCpu(output),
    ...renderMemory(output),
    ...renderClock(),
  ]);
  updateTray(renderTray(output));
}

// komorebi only works on the first desktop, komorebi.win.ahk writes which one is shown.
async function checkDesktop() {
  const answer = await fetch(`./desktop.txt?${Date.now()}`, { cache: 'no-store' }).catch(() => null);
  const other = answer?.ok && (await answer.text()).trim() === 'other';
  document.getElementById('workspaces').style.visibility = other ? 'hidden' : '';
}

providers.onOutput(render);
setInterval(checkDesktop, DESKTOP_CHECK_MS);
setInterval(checkTray, TRAY_CHECK_MS);
