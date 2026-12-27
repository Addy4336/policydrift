import Link from "next/link";
import versions from "@/lib/svanidhi.json";
import { STRINGS } from "@/lib/i18n";
import type { Language } from "@/lib/types";

// Architectural linework for the masthead. Decorative and independent of the source data.
function Archive() {
  return <svg viewBox="0 0 408 172" className="archive" fill="none" stroke="currentColor" aria-hidden>
    <defs>
      <pattern id="hatch" width="3" height="3" patternUnits="userSpaceOnUse">
        <path d="M0 3 3 0" strokeWidth=".65"/>
      </pattern>
      <g id="pavilion">
        <path fill="var(--bg)" d="M-17 119V89h34v30M-21 88h42l-5-4c0-8-9-12-16-14-7 2-16 6-16 14Z"/>
        <path d="M0 61v9m-3-2h6m-19 16h32m-33 7h34m-34 22h34M-13 113V97q5-9 10 0v16m6 0V97q5-9 10 0v16"/>
        <path fill="url(#hatch)" d="M-13 113V97q5-9 10 0v16m6 0V97q5-9 10 0v16"/>
      </g>
      <g id="wing">
        <use href="#pavilion" x="51"/>
        <path fill="var(--bg)" d="M8 164v-43h19v-8h51v8h86v43Z"/>
        <path d="M4 124h160M8 128h156M8 155h156M8 160h156M24 117h57"/>
        {Array.from({length:13},(_,i)=><path key={i} transform={`translate(${13+i*11} 132)`} fill="url(#hatch)" d="M0 20V0h5v20Zm0-14h5"/>)}
      </g>
    </defs>
    <g opacity=".35" strokeWidth=".8"><path d="M24 60h54m-8-6h32m-55 12h47m203-21h48m-31 5h52M83 88h51m146-13h36M276 80h22"/>
    <circle cx="264" cy="56" r="39" fill="var(--accent-soft)" stroke="none"/></g>
    <g strokeWidth="1.15">
      <use href="#wing"/><use href="#wing" transform="translate(408) scale(-1 1)"/>
      <path fill="var(--bg)" d="M155 103V67c0-26 24-40 49-44 25 4 49 18 49 44v36Z"/>
      <path d="M204 5v18m-5-5h10m-14 6h18m-58 34h98m-98 5h98m-98 5h98"/>
      <path fill="url(#hatch)" d="M204 23q32 14 32 35h16q-7-30-48-35M155 68h98v32h-98Z"/>
      {Array.from({length:12},(_,i)=><path key={i} fill="var(--bg)" d={`M${158+8*i} 70h4v28h-4Z`}/>)}
      <path fill="var(--bg)" d="M124 165v-57l-7-8h174l-7 8v57Z"/>
      <path d="M119 104h170m-165 5h160m-160 4h160m-160 41h160m-160 5h160"/>
      <path fill="url(#hatch)" d="M128 116h152v38H128Z"/>
      {Array.from({length:12},(_,i)=><path key={i} transform={`translate(${127+13.25*i} 114)`} fill="var(--bg)" d="M0 0h8v3H6v33h2v4H0v-4h2V3H0Z"/>)}
      <path d="M1 165h406m-297-2h188m-206 6h224M80 34q5-1 9 4 3-6 9-6m6 10q4-1 7 3 3-5 8-5"/>
    </g>
  </svg>;
}

export function PolicyMasthead({language}: {language: Language}) {
  const t = STRINGS[language];
  return <div className="policy-masthead" lang={language}>
    <div>
      <h1>{t.askTitle}</h1>
      <p className="mt-3 max-w-[62ch] text-muted">{t.askIntro}</p>
    </div>
    <Archive />
  </div>;
}

export function LoanPreview({language}: {language: Language}) {
  const copy = {
    en: ["PM SVANidhi", "Second-loan ceiling", "Compare releases"],
    hi: ["पीएम स्वनिधि", "दूसरे ऋण की सीमा", "विज्ञप्तियों की तुलना करें"],
    gu: ["પીએમ સ્વનિધિ", "બીજી લોનની મર્યાદા", "જાહેરાતો સરખાવો"],
  }[language];
  const [before, after] = versions.slice(-2);
  return <Link className="loan-preview" href={"/compare/pm-svanidhi?lang=" + language}>
    <span className="text-sm font-semibold">{copy[0]}</span>
    <span className="block text-sm">{copy[1]}</span>
    <span className="tnum my-4 flex items-center gap-3 text-2xl font-semibold tracking-tight">
      ₹{before.amount.toLocaleString("en-IN")}
      <svg width="32" height="18" stroke="currentColor" strokeWidth="1.5" fill="none" aria-hidden><path d="M0 9h30m-7-7 7 7-7 7"/></svg>
      ₹{after.amount.toLocaleString("en-IN")}
    </span>
    <span className="flex items-center gap-2 text-sm font-medium underline underline-offset-4">{copy[2]}
      <svg width="14" height="14" stroke="currentColor" strokeWidth="1.5" fill="none" aria-hidden><path d="M2 12 12 2M3 2h9v9"/></svg>
    </span>
  </Link>;
}
