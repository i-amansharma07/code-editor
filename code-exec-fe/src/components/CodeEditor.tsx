"use client";

import React from "react";
import Editor, { OnMount } from "@monaco-editor/react";

interface CodeEditorProps {
  language: string;
  code: string;
  onChange: (value: string | undefined) => void;
  onRun?: () => void;
}

export const CodeEditor: React.FC<CodeEditorProps> = ({
  language,
  code,
  onChange,
  onRun,
}) => {
  const handleEditorMount: OnMount = (editor, monaco) => {
    // Add Ctrl+Enter (Cmd+Enter on Mac) to run code
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => {
      onRun?.();
    });

    // Add Ctrl+S (Cmd+S on Mac) to prevent browser save
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
      // Just prevent default, no additional action needed as it's handled globally or just blocked here
      console.log("Ctrl+S captured in editor - preventing default browser save.");
    });
  };

  return (
    <div className="flex-1 h-full overflow-hidden border-r">
      <Editor
        height="100%"
        language={language}
        value={code}
        onChange={onChange}
        onMount={handleEditorMount}
        theme="vs-dark"
        options={{
          minimap: { enabled: false },
          fontSize: 14,
          scrollBeyondLastLine: false,
          automaticLayout: true,
          padding: { top: 16 },
        }}
      />
    </div>
  );
};
