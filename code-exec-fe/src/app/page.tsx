"use client";

import { useState, useEffect, useMemo, useCallback } from "react";
import { Header } from "@/components/Header";
import { CodeEditor } from "@/components/CodeEditor";
import { OutputPanel } from "@/components/OutputPanel";
import axios from "axios";

export default function Home() {
  const [language, setLanguage] = useState("javascript");
  const [code, setCode] = useState("");
  const [output, setOutput] = useState("");
  // const [rawOutput, setRawOutput] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleRunCode = useCallback(async () => {
    setIsLoading(true);

    const executeReq = await axios.post("http://localhost:8000/execute", {
      language,
      code,
    });
    const responseOutput = executeReq.data;
    const outputTemplate = `[${new Date().toLocaleTimeString()}] Execution Successful! in ${responseOutput.wall_time_ms} ms
       \n\nProgram output for ${language}:\n______________________\n\n${responseOutput.output}`;

    setOutput(outputTemplate);
    setIsLoading(false);
  }, [language, code]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "s") {
        e.preventDefault();
        console.log("Ctrl+S captured - preventing default browser save.");
      }

      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        handleRunCode();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [handleRunCode]);

  const handleLanguageChange = useCallback((newLanguage: string) => {
    setLanguage(newLanguage);
  }, []);

  return (
    <main className="flex flex-col h-screen overflow-hidden">
      <Header
        language={language}
        onLanguageChange={handleLanguageChange}
        onRun={handleRunCode}
        isLoading={isLoading}
      />
      <div className="flex flex-1 overflow-hidden">
        <CodeEditor
          language={language}
          code={code}
          onChange={(value) => setCode(value || "")}
          onRun={handleRunCode}
        />
        <OutputPanel output={output} isLoading={isLoading} />
      </div>
    </main>
  );
}
