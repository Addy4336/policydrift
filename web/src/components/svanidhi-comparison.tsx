"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import versions from "@/lib/svanidhi.json";
import { formatDate, todayISO } from "@/lib/format";
import { LANGUAGE_NAMES } from "@/lib/i18n";
import { LANGUAGES } from "@/lib/types";
import { AskClient } from "./ask-client";
import { useLanguage } from "./language-provider";

const copy = {
  en: {
    title: "How did the second loan change?", scheme: "PM SVANidhi · Street vendors",
    date: "Compare as of", amount: "Second-loan ceiling on the selected date", old: "Earlier rule", current: "Restructured rule",
    sources: "What the releases say", source: "Open PIB release", selected: "Selected rule",
    provisional: "The timeline uses approval dates. The exact operational dates still need confirmation.",
    outside: "No reviewed version covers this date.", share: "Copy comparison link", copied: "Link copied",
    follow: "Ask a follow-up about this loan", context: "Under PM SVANidhi’s second loan tranche",
  },
  hi: {
    title: "दूसरे ऋण की सीमा कैसे बदली?", scheme: "पीएम स्वनिधि · रेहड़ी-पटरी विक्रेता",
    date: "तारीख चुनें", amount: "चुनी गई तारीख पर दूसरे ऋण की अधिकतम राशि", old: "पहले का नियम", current: "पुनर्गठित नियम",
    sources: "आधिकारिक विज्ञप्तियाँ क्या कहती हैं", source: "PIB विज्ञप्ति खोलें", selected: "चुना गया नियम",
    provisional: "समयरेखा में मंज़ूरी की तारीखें हैं। नियम लागू होने की सटीक तारीखों की पुष्टि बाकी है।",
    outside: "इस तारीख के लिए कोई सत्यापित संस्करण उपलब्ध नहीं है।", share: "तुलना का लिंक कॉपी करें", copied: "लिंक कॉपी हुआ",
    follow: "इस ऋण के बारे में प्रश्न पूछें", context: "पीएम स्वनिधि के दूसरे ऋण के संदर्भ में",
  },
  gu: {
    title: "બીજી લોનની મર્યાદા કેવી રીતે બદલાઈ?", scheme: "પીએમ સ્વનિધિ · શેરી વિક્રેતાઓ",
    date: "તારીખ પસંદ કરો", amount: "પસંદ કરેલી તારીખે બીજી લોનની મહત્તમ રકમ", old: "અગાઉનો નિયમ", current: "સુધારેલો નિયમ",
    sources: "સત્તાવાર જાહેરાતોમાં શું લખ્યું છે", source: "PIB જાહેરાત ખોલો", selected: "પસંદ કરેલો નિયમ",
    provisional: "સમયરેખા મંજૂરીની તારીખો દર્શાવે છે. અમલની ચોક્કસ તારીખોની પુષ્ટિ બાકી છે.",
    outside: "આ તારીખ માટે ચકાસેલી આવૃત્તિ ઉપલબ્ધ નથી.", share: "સરખામણીની લિંક કૉપિ કરો", copied: "લિંક કૉપિ થઈ",
    follow: "આ લોન વિશે પ્રશ્ન પૂછો", context: "પીએમ સ્વનિધિની બીજી લોનના સંદર્ભમાં",
  },
};

function validDate(value: string | null): value is string {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const parsed = new Date(value);
  return Number.isFinite(+parsed) && parsed.toISOString().startsWith(value) && value <= todayISO();
}

const money = (n: number) => "₹" + n.toLocaleString("en-IN");

export function SvanidhiComparison() {
  const search = useSearchParams();
  const preference = useLanguage();
  const language = LANGUAGES.find(l => l === search.get("lang")) ?? preference.language;
  const requested = search.get("date");
  const day = validDate(requested) ? requested : todayISO();
  const t = copy[language];
  const selected = versions.find(v => v.start <= day && (!v.end || day <= v.end));
  const [shared, setShared] = useState("");
  const [fallback, setFallback] = useState("");
  function url(lang = language, date = day) {
    const link = new URL(window.location.href);
    link.searchParams.set("lang", lang);
    link.searchParams.set("date", date);
    return link.href;
  }
  function change(lang = language, date = day) {
    window.history.replaceState(null, "", url(lang, date));
    preference.setLanguage(lang);
    setShared("");
    setFallback("");
  }
  async function share() {
    const link = url();
    try {
      await navigator.clipboard.writeText(link);
      setShared(t.copied);
    } catch {
      setFallback(link);
    }
  }
  return (
    <article lang={language} className="mx-auto max-w-5xl px-4 py-8 sm:px-8 sm:py-12">
      <div className="flex flex-wrap items-center justify-between gap-4 text-sm">
        <p className="font-medium text-accent-strong">{t.scheme}</p>
        <div className="flex flex-wrap gap-1 rounded-lg border border-border bg-surface p-1">
          {LANGUAGES.map(l => <button key={l} lang={l} aria-pressed={l === language} onClick={() => change(l)}
            className="rounded px-3 py-2 aria-pressed:bg-accent-soft aria-pressed:font-semibold">{LANGUAGE_NAMES[l]}</button>)}
        </div>
      </div>
      <h1 className="my-6 max-w-3xl text-4xl font-semibold tracking-tight sm:text-5xl">{t.title}</h1>
      <section className="rounded-2xl bg-accent-soft p-5 sm:p-8">
        <div className="flex flex-wrap justify-between gap-6">
          <div aria-live="polite"><p className="text-sm text-muted">{t.amount}</p>
            <p data-testid="selected-amount" className={selected ? "mt-2 text-5xl font-semibold tracking-tight text-accent-strong" : "mt-2 font-medium"}>{selected ? money(selected.amount) : t.outside}</p>
          </div>
          <label className="grid content-start gap-2 text-sm">{t.date}
            <input type="date" value={day} max={todayISO()} onChange={e => { if (validDate(e.target.value)) change(language, e.target.value); }}
              className="rounded-lg border border-border bg-surface px-3 py-2" />
          </label>
        </div>
        <div className="mt-6 flex flex-wrap items-center gap-2 border-t border-border-strong pt-5">
          {versions.map((v, i) => <button key={v.version} aria-pressed={selected === v}
            onClick={() => change(language, v.start)} className="rounded-full border border-border-strong px-4 py-2 text-sm aria-pressed:bg-surface aria-pressed:font-semibold">
            {i === versions.length - 1 ? t.current : t.old} · {money(v.amount)}
          </button>)}
        </div>
        <p className="mt-4 text-sm text-muted">{t.provisional}</p>
      </section>
      <div className="mt-8 flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-semibold">{t.sources}</h2>
        <button onClick={share} className="rounded-lg border border-border bg-surface px-4 py-2 text-sm">{t.share}</button>
        <span role="status" className="text-sm">{shared}</span>
        {fallback && <input aria-label={t.share} readOnly value={fallback} onFocus={e => e.target.select()} className="w-full" />}
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        {versions.map((v, i) => {
          const [before, after] = v.passage.split(v.quote);
          return <section key={v.version} className={`rounded-xl border bg-surface p-5 ${selected === v ? "border-accent" : "border-border"}`}>
            <h3 className="font-semibold">{i === versions.length - 1 ? t.current : t.old} · {money(v.amount)}</h3>
            <p className="mt-1 text-sm text-muted">{formatDate(v.published, language)} {selected === v && "· " + t.selected}</p>
            <blockquote lang="en" className="my-4 text-sm leading-7">{before}<mark className="rounded bg-accent-soft px-0.5 text-accent-strong">{v.quote}</mark>{after}</blockquote>
            <a className="text-sm font-medium text-accent-strong underline" href={v.url} target="_blank" rel="noreferrer">{t.source} ↗</a>
          </section>;
        })}
      </div>
      {selected && <details className="mt-6 rounded-xl border border-border bg-surface p-5">
        <summary className="cursor-pointer font-semibold">{t.follow}</summary>
        <AskClient key={language + day} comparison={{ language, date: day, context: t.context }} />
      </details>}
    </article>
  );
}
