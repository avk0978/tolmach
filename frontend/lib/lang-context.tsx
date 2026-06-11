"use client";
import { createContext, useContext, useState, useEffect } from "react";
import { Lang, BROWSER_LANG_MAP, translations, T } from "./i18n";

type LangCtx = { lang: Lang; setLang: (l: Lang) => void; t: T };

const LangContext = createContext<LangCtx>({
  lang: "EN",
  setLang: () => {},
  t: translations.EN,
});

export function LangProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("EN");

  useEffect(() => {
    const saved = localStorage.getItem("tolmach_lang") as Lang | null;
    if (saved && saved in translations) {
      setLangState(saved);
    } else {
      const bl = navigator.language.split("-")[0].toLowerCase();
      setLangState(BROWSER_LANG_MAP[bl] ?? "EN");
    }
  }, []);

  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem("tolmach_lang", l);
  };

  return (
    <LangContext.Provider value={{ lang, setLang, t: translations[lang] }}>
      {children}
    </LangContext.Provider>
  );
}

export function useLang() {
  return useContext(LangContext);
}
