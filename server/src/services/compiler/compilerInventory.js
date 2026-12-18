import {execFile} from "child_process";
import path from "path";
import {promisify} from "util";
import semver from "semver";
import {CompilerResolutionError} from "../../utils/compilerError.js";

const execFileAsync = promisify(execFile);

let cachedInventory = null;
let cacheTimestamp = 0;
const CACHE_TTL_MS = 30_000;

function getSolcSelectPath()
{
	const binName = process.platform === "win32" ? "solc-select.exe" : "solc-select";
	if (process.env.SLITHER_BIN)
	{
		const venvBin = path.dirname(process.env.SLITHER_BIN);
		return path.join(venvBin, binName);
	}
	return binName;
}

export async function getInstalledCompilers({forceRefresh = false} = {})
{
	const now = Date.now();
	if (!forceRefresh && cachedInventory && now - cacheTimestamp < CACHE_TTL_MS)
	{
		return cachedInventory;
	}

	const solcSelectBin = getSolcSelectPath();
	const venvBin = process.env.SLITHER_BIN ? path.dirname(process.env.SLITHER_BIN) : "";

	let stdout;
	try
	{
		const result = await execFileAsync(solcSelectBin, ["versions"], {
			timeout: 5000,
			windowsHide: true,
			env: {
				...process.env,
				PATH: venvBin ? `${venvBin}${path.delimiter}${process.env.PATH}` : process.env.PATH,
			},
		});
		stdout = result.stdout;
	}
	catch (err)
	{
		throw new CompilerResolutionError(
			`Failed to execute solc-select at ${solcSelectBin}: ${err.message}`,
			"SOLC_SELECT_UNAVAILABLE",
			{originalError: err.message}
		);
	}

	const versionsSet = new Set();
	let activeVersion = null;

	for (const rawLine of stdout.split(/\r?\n/))
	{
		const line = rawLine.trim();
		if (!line) continue;

		// Matches "0.8.26" or "0.8.19 (current, set by ...)"
		const match = line.match(/^(\d+\.\d+\.\d+)(?:\s+\((current[^)]*)\))?$/);
		if (match)
		{
			const validVersion = semver.valid(match[1]);
			if (validVersion)
			{
				versionsSet.add(validVersion);
				if (match[2])
				{
					activeVersion = validVersion;
				}
			}
		}
	}

	const installedVersions = Array.from(versionsSet).sort(semver.rcompare);

	if (installedVersions.length === 0)
	{
		throw new CompilerResolutionError(
			"No Solidity compiler versions are installed via solc-select.",
			"NO_COMPILERS_INSTALLED"
		);
	}

	cachedInventory = {
		installedVersions,
		activeVersion,
	};
	cacheTimestamp = now;

	return cachedInventory;
}
