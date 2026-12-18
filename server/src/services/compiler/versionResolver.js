import semver from "semver";
import {CompilerResolutionError} from "../../utils/compilerError.js";

export function normalizeSolidityPragma(rawPragma)
{
	if (!rawPragma || typeof rawPragma !== "string")
	{
		throw new CompilerResolutionError(
			"Missing or empty Solidity pragma constraint.",
			"MISSING_PRAGMA"
		);
	}

	const branches = rawPragma.split("||").map((branch) => {
		let normalized = branch.trim();

		// Insert spaces before operators when written without spaces (e.g., ">=0.8.0<0.9.0")
		normalized = normalized.replace(/([^\s|<>=^~])([<>=^~]+)/g, "$1 $2");

		// Remove whitespace between operator and version (e.g., ">= 0.8.19" -> ">=0.8.19")
		normalized = normalized.replace(/([<>=^~]+)\s+(\d)/g, "$1$2");

		// Solidity tilde (~0.x.y) allows up to the next minor version (<0.(x+1).0), unlike npm semver
		normalized = normalized.replace(/~0\.(\d+)\.(\d+)/g, (_, minor, patch) => {
			const nextMinor = Number(minor) + 1;
			return `>=0.${minor}.${patch} <0.${nextMinor}.0`;
		});

		return normalized.replace(/\s+/g, " ").trim();
	});

	const finalRange = branches.join(" || ");

	if (!semver.validRange(finalRange))
	{
		throw new CompilerResolutionError(
			`Invalid Solidity pragma syntax: "${rawPragma}"`,
			"INVALID_PRAGMA_SYNTAX",
			{rawPragma, attemptedNormalization: finalRange}
		);
	}

	return finalRange;
}

export function resolveBestCompiler({detectedPragmas, installedVersions})
{
	const filesWithPragmas = detectedPragmas.filter((item) => item.hasPragma);

	if (filesWithPragmas.length === 0)
	{
		throw new CompilerResolutionError(
			"Uploaded Solidity contract does not declare a pragma solidity version.",
			"MISSING_PRAGMA",
			{files: detectedPragmas.map((f) => f.filePath)}
		);
	}

	const normalizedEntries = filesWithPragmas.map((entry) => ({
		filePath: entry.filePath,
		rawPragma: entry.rawPragma,
		normalizedRange: normalizeSolidityPragma(entry.rawPragma),
	}));

	// Verify multi-file constraint intersection
	for (let i = 0; i < normalizedEntries.length; i++)
	{
		for (let j = i + 1; j < normalizedEntries.length; j++)
		{
			const a = normalizedEntries[i];
			const b = normalizedEntries[j];
			if (!semver.intersects(a.normalizedRange, b.normalizedRange))
			{
				throw new CompilerResolutionError(
					`Incompatible pragma constraints across uploaded files (${a.rawPragma} vs ${b.rawPragma}).`,
					"INCOMPATIBLE_PROJECT_PRAGMAS",
					{fileA: a, fileB: b}
				);
			}
		}
	}

	const sortedInstalled = [...installedVersions].sort(semver.rcompare);

	const compatibleInstalledVersions = sortedInstalled.filter((version) =>
		normalizedEntries.every((entry) => semver.satisfies(version, entry.normalizedRange))
	);

	if (compatibleInstalledVersions.length === 0)
	{
		throw new CompilerResolutionError(
			`No pre-installed solc version satisfies pragma: ${normalizedEntries
				.map((e) => e.rawPragma)
				.join(" AND ")}`,
			"NO_COMPATIBLE_COMPILER_INSTALLED",
			{
				requiredRanges: normalizedEntries.map((e) => e.normalizedRange),
				installedVersions: sortedInstalled,
			}
		);
	}

	return {
		resolvedVersion: compatibleInstalledVersions[0],
		normalizedRanges: normalizedEntries.map((e) => e.normalizedRange),
		compatibleInstalledVersions,
	};
}
