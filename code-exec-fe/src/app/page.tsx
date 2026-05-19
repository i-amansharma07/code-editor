"use client";

import { useState, useEffect, useMemo, useCallback } from "react";
import { Header } from "@/components/Header";
import { CodeEditor } from "@/components/CodeEditor";
import { OutputPanel } from "@/components/OutputPanel";
import axios from "axios";
import { runCode } from "@/actions/code.action";

export default function Home() {
  const [language, setLanguage] = useState("javascript");
  const [code, setCode] = useState("");
  const [output, setOutput] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleRunCode = useCallback(async () => {
    setIsLoading(true);

    if (code.length === 0) {
      setOutput(
        `[${new Date().toLocaleTimeString()}] No code to execute. Please write some code and try again.`,
      );
      setIsLoading(false);
      return;
    }

    await new Promise((resolve) => setTimeout(resolve, 2000));
    const executeReq = await runCode({ code, language });
    const responseOutput = executeReq.response;
    console.log("Received response from server:", responseOutput);

    const outputTemplate = `[${new Date().toLocaleTimeString()}] Execution Successful! in ${responseOutput.wall_time_ms} ms
       \n\nProgram output for ${language}:\n______________________\n\n${responseOutput.output}`;

    setOutput(outputTemplate);
    setIsLoading(false);
  }, [language, code]);


  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "s") {
        e.preventDefault();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [handleRunCode]);

  const handleLanguageChange = useCallback((newLanguage: string) => {
    setCode(""); // Clear code editor when language changes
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
