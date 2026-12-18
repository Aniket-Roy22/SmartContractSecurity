import fs from "fs/promises";
import path from "path";
import {CompilerResolutionError} from "../../utils/compilerError.js";

function stripCommentsAndStrings(source)
{
	return source.replace(
		/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\/\/[^\r\n]*|\/\*[\s\S]*?\*\//g,
		""
	);
}

export async function detectPragmas(filePathsInput)
{
	const filePaths = Array.isArray(filePathsInput) ? filePathsInput : [filePathsInput];

	if (filePaths.length === 0 || !filePaths[0])
	{
		throw new CompilerResolutionError(
			"No Solidity files provided for pragma detection.",
			"NO_FILES_PROVIDED"
		);
	}

	const detectedPragmas = await Promise.all(
		filePaths.map(async (filePath) => {
			const resolvedPath = path.resolve(filePath);
			const rawContent = await fs.readFile(resolvedPath, "utf8");
			const cleanCode = stripCommentsAndStrings(rawContent);

			const pragmaRegex = /\bpragma\s+solidity\s+([^;]+);/g;
			const matches = [...cleanCode.matchAll(pragmaRegex)].map((m) =>
				m[1].replace(/\s+/g, " ").trim()
			);

			if (matches.length === 0)
			{
				return {
					filePath: resolvedPath,
					rawPragma: null,
					hasPragma: false,
				};
			}

			return {
				filePath: resolvedPath,
				rawPragma: matches.join(" "),
				hasPragma: true,
			};
		})
	);

	return {detectedPragmas};
}
