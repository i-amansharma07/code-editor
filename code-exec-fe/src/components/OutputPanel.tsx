"use client";

import React from "react";
import { Loader2 } from "lucide-react";

interface OutputPanelProps {
  output: string;
  isLoading: boolean;
}

export const OutputPanel: React.FC<OutputPanelProps> = ({
  output,
  isLoading,
}) => {
  return (
    <div className="w-1/3 h-full flex flex-col bg-muted/30">
      <div className="px-4 py-2 border-b bg-background/50 text-sm font-medium">
        Output
      </div>
      <div className="flex-1 p-4 font-mono text-sm overflow-auto">
        {isLoading ? (
          <div className="flex items-center gap-2 text-muted-foreground">
            <Loader2 className="animate-spin" size={16} />
            <span>Executing code...</span>
          </div>
        ) : output ? (
          <pre className="whitespace-pre-wrap">{output}</pre>
        ) : (
          <span className="text-muted-foreground italic">
            Click "Run Code" to see the output here.
          </span>
        )}
      </div>
    </div>
  );
};
