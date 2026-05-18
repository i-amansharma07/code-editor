"use client";

import React from "react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Play } from "lucide-react";

interface HeaderProps {
  language: string;
  onLanguageChange: (value: string) => void;
  onRun: () => void;
  isLoading: boolean;
}

const languages = [
  { label: "JavaScript", value: "javascript" },
  { label: "TypeScript", value: "typescript" },
  { label: "Python", value: "python" },
  { label: "Java", value: "java" },
  { label: "C++", value: "cpp" },
];

export const Header: React.FC<HeaderProps> = ({
  language,
  onLanguageChange,
  onRun,
  isLoading,
}) => {
  return (
    <header className="flex items-center justify-between px-6 py-3 border-b bg-background">
      <div className="flex items-center gap-4">
        <h1 className="text-xl font-bold tracking-tight">CodeExec</h1>
        <Select value={language} onValueChange={onLanguageChange}>
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Select Language" />
          </SelectTrigger>
          <SelectContent>
            {languages.map((lang) => (
              <SelectItem key={lang.value} value={lang.value}>
                {lang.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <Button 
        onClick={onRun} 
        disabled={isLoading}
        className="gap-2"
      >
        <Play size={16} fill="currentColor" />
        {isLoading ? "Running..." : "Run Code"}
      </Button>
    </header>
  );
};
