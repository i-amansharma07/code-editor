"use server";

import axios from "axios";

const testCases = [
  [2, 4],
  [3, 9],
  [4, 16],
];

export async function runCode({
  code,
  language,
}: {
  code: string;
  language: string;
}) {
  // Embed testCases as a literal, then append the driver logic
  const driverCode = `
${code}

const testCases = ${JSON.stringify(testCases)};

const results = testCases.map((tc) => {
  const actual = square(tc[0]);
  if (actual === tc[1]) {
    return { input: tc[0], expected: tc[1], result: "pass" };
  } else {
    return { input: tc[0], expected: tc[1], actual, result: "fail" };
  }
});

console.log(JSON.stringify(results));
`;
  // Send the combined code, not the raw user code
  const executeCode = await axios.post("http://localhost:8000/execute", {
    language,
    code: driverCode,
  });

  console.log(executeCode.data);
  

  return { response: executeCode.data };
}