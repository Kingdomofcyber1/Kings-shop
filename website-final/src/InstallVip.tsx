import { useEffect, useRef, useState } from 'react';

type Props = { ar: boolean; installPrompt: any; clearInstallPrompt: () => void };

// One clear persisted state per device (Ali 2026-12-26 16:00: the card came
// twice). Installed or notifications-granted => never show the card again.
// Dismiss persists 14 days. Shown at most once per browser session.
export const INSTALL_STATE_KEY = 'ks-install-vip-state-v2';
const DISMISS_KEY = 'ks-install-vip-dismissed-until'; // legacy, kept in sync
const SESSION_SHOWN_KEY = 'ks-install-vip-shown-session';
const DAY = 24 * 60 * 60 * 1000;

export type InstallState = {
  installed?: boolean;
  notifications?: 'granted' | 'denied';
  dismissedUntil?: number;
  lastShownAt?: number;
};

export function readInstallState(): InstallState {
  try {
    const raw = localStorage.getItem(INSTALL_STATE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    const state: InstallState = parsed && typeof parsed === 'object' ? parsed : {};
    // Migrate the old dismiss-only key.
    const legacy = Number(localStorage.getItem(DISMISS_KEY) || 0);
    if (legacy > (state.dismissedUntil || 0)) state.dismissedUntil = legacy;
    return state;
  } catch { return {}; }
}
export function writeInstallState(patch: InstallState): InstallState {
  const next = { ...readInstallState(), ...patch };
  try {
    localStorage.setItem(INSTALL_STATE_KEY, JSON.stringify(next));
    if (next.dismissedUntil) localStorage.setItem(DISMISS_KEY, String(next.dismissedUntil));
  } catch { /* private mode */ }
  return next;
}
export function markInstalled() { writeInstallState({ installed: true }); }
export function isInstalledPersisted() { return readInstallState().installed === true; }

export function isStandalone() {
  return matchMedia('(display-mode: standalone)').matches ||
    matchMedia('(display-mode: minimal-ui)').matches ||
    matchMedia('(display-mode: fullscreen)').matches ||
    (navigator as any).standalone === true;
}
// True when running installed, or we already know this device installed it.
export function isInstalled() { return isStandalone() || isInstalledPersisted(); }

// Chromium: detect an already-installed related web app from a browser tab.
export async function hasInstalledRelatedApp(): Promise<boolean> {
  try {
    const nav = navigator as any;
    if (typeof nav.getInstalledRelatedApps !== 'function') return false;
    const apps = await nav.getInstalledRelatedApps();
    if (Array.isArray(apps) && apps.length > 0) { markInstalled(); return true; }
  } catch { /* unsupported / no related_applications */ }
  return false;
}
export function notificationsGranted() {
  return readInstallState().notifications === 'granted' ||
    ('Notification' in window && Notification.permission === 'granted');
}
// Card gate: never again once installed or notifications are on.
export function shouldShowInstallCard(now = Date.now()) {
  const s = readInstallState();
  if (isInstalled() || s.installed) return false;
  if (notificationsGranted()) return false;
  if ((s.dismissedUntil || 0) > now) return false;
  try { if (sessionStorage.getItem(SESSION_SHOWN_KEY) === '1') return false; } catch { /* ignore */ }
  return true;
}

export function isIosSafari(ua = navigator.userAgent) {
  const ios = /iPhone|iPad|iPod/i.test(ua) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const safari = /Safari/i.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS/i.test(ua);
  return ios && safari;
}
export function isAndroid(ua = navigator.userAgent) { return /Android/i.test(ua); }
const buzz = () => { try { navigator.vibrate?.(12); } catch { /* unsupported */ } };

export default function InstallVip({ ar, installPrompt, clearInstallPrompt }: Props) {
  const [visible, setVisible] = useState(false);
  const [notif, setNotif] = useState<string>('');
  const [notifDone, setNotifDone] = useState(
    () => notificationsGranted() || readInstallState().notifications === 'denied' ||
      ('Notification' in window && Notification.permission === 'denied'));
  const decidedRef = useRef(false); // decide once; installPrompt changes must not re-show
  const preview = new URLSearchParams(location.search).get('install');
  const ios = preview === 'ios' || isIosSafari();
  const android = preview === 'android' || isAndroid();

  useEffect(() => {
    const installed = () => { markInstalled(); setVisible(false); clearInstallPrompt(); };
    addEventListener('appinstalled', installed);
    if (decidedRef.current) return () => removeEventListener('appinstalled', installed);
    decidedRef.current = true;
    let t: ReturnType<typeof setTimeout> | undefined;
    let cancelled = false;
    (async () => {
      if (!preview) {
        if (isStandalone()) { markInstalled(); return; }
        if (await hasInstalledRelatedApp()) return;
        if (!shouldShowInstallCard()) return;
        if (!ios && !android && !installPrompt) return;
      }
      t = setTimeout(() => {
        if (cancelled) return;
        if (!preview && !shouldShowInstallCard()) return;
        setVisible(true);
        if (!preview) {
          try { sessionStorage.setItem(SESSION_SHOWN_KEY, '1'); } catch { /* ignore */ }
          writeInstallState({ lastShownAt: Date.now() });
        }
      }, preview ? 50 : 2500);
    })();
    return () => { cancelled = true; clearTimeout(t); removeEventListener('appinstalled', installed); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!visible) return null;
  const dismiss = () => {
    buzz();
    writeInstallState({ dismissedUntil: Date.now() + 14 * DAY });
    setVisible(false);
  };
  const doInstall = async () => {
    buzz();
    if (!installPrompt) return;
    await installPrompt.prompt();
    let outcome = '';
    try { outcome = (await installPrompt.userChoice)?.outcome || ''; } catch { /* dismissed */ }
    clearInstallPrompt();
    if (outcome === 'accepted') markInstalled();
    else writeInstallState({ dismissedUntil: Date.now() + 14 * DAY });
    setVisible(false);
  };
  const enableNotifications = async () => {
    buzz();
    if (!('Notification' in window)) {
      setNotif(ar ? 'الإشعارات غير مدعومة على المتصفح ده.' : 'Notifications are not supported in this browser.');
      setNotifDone(true);
      return;
    }
    const result = await Notification.requestPermission();
    if (result === 'granted') {
      writeInstallState({ notifications: 'granted' });
      setNotifDone(true);
      setNotif(ar ? 'تمام، إشعارات Kings Shop مفعلة.' : 'Kings Shop notifications are on.');
      // Granted => never show this card again; close after a short confirm.
      setTimeout(() => setVisible(false), 1600);
    } else {
      if (result === 'denied') writeInstallState({ notifications: 'denied' });
      setNotifDone(result === 'denied');
      setNotif(ar ? 'تمام، من غير إشعارات. تقدر تفعّلها بعدين من إعدادات المتصفح.' : 'No problem. You can enable them later in browser settings.');
    }
  };

  return (
    <aside className="installVip" role="dialog" aria-label={ar ? 'ثبّت Kings Shop' : 'Install Kings Shop'}>
      <img src="./icons/apple-touch-icon.png?v=20261226" width={56} height={56} alt="" />
      <div className="installVipText">
        <strong>{ar ? '👑 Kings Shop على شاشتك الرئيسية' : '👑 Kings Shop on your home screen'}</strong>
        <p>{ar
          ? 'تجربة VIP أسرع: افتح المتجر بضغطة واحدة، من غير ما تدور على اللينك.'
          : 'A faster VIP experience: open the shop in one tap, no hunting for the link.'}</p>
        {ios ? (
          <ol className="installSteps">
            <li>{ar ? 'دوس زر المشاركة ⤴ في Safari' : 'Tap the Share button ⤴ in Safari'}</li>
            <li>{ar ? 'اختار «إضافة إلى الشاشة الرئيسية»' : 'Choose “Add to Home Screen”'}</li>
            <li>{ar ? 'دوس «إضافة» — وخلاص، أيقونة Kings Shop عندك 👑' : 'Tap “Add” — Kings Shop is on your home screen 👑'}</li>
          </ol>
        ) : android && !installPrompt ? (
          <ol className="installSteps">
            <li>{ar ? 'افتح قائمة المتصفح ⋮' : 'Open the browser menu ⋮'}</li>
            <li>{ar ? 'اختار «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية»' : 'Choose “Install app” or “Add to Home screen”'}</li>
          </ol>
        ) : null}
        {notif && <p role="status" className="installVipNote">{notif}</p>}
        <div className="installVipActions">
          {installPrompt && !ios && (
            <button type="button" className="gold btn" onClick={doInstall}>
              {ar ? '📲 ثبّت التطبيق' : '📲 Install app'}
            </button>
          )}
          {!notifDone && (
            <button type="button" className="btn" onClick={enableNotifications}>
              {ar ? '🔔 فعّل الإشعارات' : '🔔 Enable notifications'}
            </button>
          )}
          <button type="button" className="installVipLater" onClick={dismiss}>
            {ar ? 'بعدين' : 'Later'}
          </button>
        </div>
      </div>
      <button type="button" className="installVipClose" aria-label={ar ? 'إغلاق' : 'Close'} onClick={dismiss}>×</button>
    </aside>
  );
}
