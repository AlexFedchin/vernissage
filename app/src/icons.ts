const s = (d: string) => `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
export const I = {
  morning: s('<path d="M3 18h18M6.5 18a5.5 5.5 0 0 1 11 0M12 4v4M9.5 6.2 12 3.8l2.5 2.4M4.2 11.2l1.7 1.2M19.8 11.2l-1.7 1.2"/>'),
  noon: s('<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>'),
  golden: s('<path d="M3 18h18M7 18a5 5 0 0 1 10 0M12 9V7M5.5 12.5l1 .8M18.5 12.5l-1 .8M6 21h12"/>'),
  dusk: s('<path d="M3 18h18M8 18a4 4 0 0 1 8 0M12 4v5M9.5 6.8 12 9.2l2.5-2.4M6 21h12"/>'),
  night: s('<path d="M19.5 14.2A8 8 0 0 1 9.8 4.5a8 8 0 1 0 9.7 9.7Z"/>'),
  clear: s('<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>'),
  cloudy: s('<path d="M7 18.5h9.5a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 6.6 9.6 4.5 4.5 0 0 0 7 18.5Z"/>'),
  rain: s('<path d="M7 15h9.5a3.8 3.8 0 0 0 .6-7.55A5.3 5.3 0 0 0 6.8 6.6 4.3 4.3 0 0 0 7 15ZM8.5 18l-.8 2M12.5 18l-.8 2M16.5 18l-.8 2"/>'),
  lamp: s('<path d="M8.5 4h7l3 8h-13l3-8ZM12 12v8M8.5 20h7"/>'),
  spot: s('<path d="M4 4h16M12 4v3M9 7h6l1 4H8l1-4ZM7.5 14 5 20M12 14v6M16.5 14l2.5 6"/>'),
  crop: s('<path d="M7 3v14h14M3 7h14v14"/>'), swap: s('<path d="M4 9h14l-3.5-3.5M20 15H6l3.5 3.5"/>'), link: s('<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>'),
  unlink: s('<path d="m13 18-1 1a4 4 0 0 1-5.7-5.7l2-2M11 6l1-1a4 4 0 0 1 5.7 5.7l-2 2M4 4l16 16"/>'), close: s('<path d="M6 6l12 12M18 6 6 18"/>'), rotate: s('<path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6"/>'), check: s('<path d="m5 12.5 4.5 4.5L19 7.5"/>'), plus: s('<path d="M12 5v14M5 12h14"/>'), info: s('<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>'), chevron: s('<path d="m9 6 6 6-6 6"/>'), center: s('<path d="M12 3v18M3 12h18"/><rect x="7" y="8" width="10" height="8"/>'),
};
