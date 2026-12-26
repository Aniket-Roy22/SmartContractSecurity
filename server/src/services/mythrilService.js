import {spawn} from "child_process";
import path from "path";
import {fileURLToPath} from "url";

const currentDir = path.dirname(fileURLToPath(import.meta.url));

// Default Mythril executable inside your dedicated virtual environment.
const defaultMythrilBin = path.resolve(currentDir, "../.mythril-venv/bin/myth");

function getPositiveInteger(value, fallback)
{
	const parsed = Number(value);
	return Number.isInteger(parsed) && parsed > 0 ? parsed : fallback;
}

export function runMythril(filePath, solcVersion = null, options = {})
{
	return new Promise((resolve, reject) => {
		// --------------------------------
		// 1. Configuration
		// --------------------------------

		const mythrilBin = process.env.MYTHRIL_BIN || defaultMythrilBin;

		const mythrilBinDir = path.dirname(mythrilBin);

		const executionTimeout = getPositiveInteger(
			options.executionTimeout ?? process.env.MYTHRIL_EXECUTION_TIMEOUT,
			120,
		);

		const maxDepth = getPositiveInteger(
			options.maxDepth ?? process.env.MYTHRIL_MAX_DEPTH,
			32,
		);

		const transactionCount = getPositiveInteger(
			options.transactionCount ?? process.env.MYTHRIL_TRANSACTION_COUNT,
			1,
		);

		const solverTimeout = getPositiveInteger(
			options.solverTimeout ?? process.env.MYTHRIL_SOLVER_TIMEOUT,
			10000,
		);

		// Hard timeout controlled by Node.js.
		// This is separate from Mythril's internal execution timeout.
		const processTimeout = getPositiveInteger(
			options.processTimeoutMs ?? process.env.MYTHRIL_PROCESS_TIMEOUT_MS,
			executionTimeout * 1000 + 15000,
		);

		const killGracePeriod = getPositiveInteger(
			options.killGracePeriodMs,
			3000,
		);

		// --------------------------------
		// 2. Environment
		// --------------------------------

		const env = {
			...process.env,

			PATH: `${mythrilBinDir}${path.delimiter}${process.env.PATH || ""}`,
		};

		// solc-select uses SOLC_VERSION to select the compiler version.
		if (solcVersion) {
			env.SOLC_VERSION = solcVersion;
		}

		// --------------------------------
		// 3. Mythril arguments
		// --------------------------------

		const args = [
			"analyze",
			filePath,

			"-o",
			"json",

			"-t",
			String(transactionCount),

			"--max-depth",
			String(maxDepth),

			"--execution-timeout",
			String(executionTimeout),

			"--solver-timeout",
			String(solverTimeout),
		];

		// --------------------------------
		// 4. Execute Mythril
		// --------------------------------

		const childProcess = spawn(mythrilBin, args, {
			env,
			windowsHide: true,

			// Allows us to terminate the process group on Linux/WSL.
			detached: process.platform !== "win32",
		});

		let stdout = "";
		let stderr = "";

		let timedOut = false;
		let finished = false;

		let timeoutTimer;
		let killTimer;

		const cleanupTimers = () => {
			clearTimeout(timeoutTimer);
			clearTimeout(killTimer);
		};

		const killProcess = (signal) => {
			try
			{
				if (process.platform !== "win32" && childProcess.pid)
				{
					process.kill(-childProcess.pid, signal);
				}
				else
				{
					childProcess.kill(signal);
				}
			}
			catch (error)
			{
				if (error.code !== "ESRCH")
				{
					console.error("Mythril process termination error:", error);
				}
			}
		};

		// --------------------------------
		// 5. Hard timeout
		// --------------------------------

		timeoutTimer = setTimeout(() => {
			if (finished) return;

			timedOut = true;

			console.warn(
				`Mythril exceeded its ${processTimeout}ms process timeout.`,
			);

			killProcess("SIGTERM");

			// Force termination if graceful termination fails.
			killTimer = setTimeout(() => {
				if (!finished) {
					killProcess("SIGKILL");
				}
			}, killGracePeriod);
		}, processTimeout);

		// --------------------------------
		// 6. Capture output
		// --------------------------------

		childProcess.stdout.on("data", (data) => {
			stdout += data.toString();
		});

		childProcess.stderr.on("data", (data) => {
			stderr += data.toString();
		});

		// --------------------------------
		// 7. Handle process errors
		// --------------------------------

		childProcess.on("error", (error) => {
			if (finished) return;

			finished = true;
			cleanupTimers();

			reject(error);
		});

		// --------------------------------
		// 8. Handle process completion
		// --------------------------------

		childProcess.on("close", (code, signal) => {
			if (finished) return;

			finished = true;
			cleanupTimers();

			let result = null;
			let parseError = null;

			try
			{
				if (stdout.trim())
				{
					result = JSON.parse(stdout);
				}
				else
				{
					parseError = "Mythril returned empty output.";
				}
			}
			catch (error)
			{
				parseError = `Failed to parse Mythril JSON: ${error.message}`;
			}

			const success = code === 0 && !timedOut && result !== null;

			resolve({
				success,
				exitCode: code,
				signal,

				timedOut,

				result,

				error: stderr || parseError,

				limits: {
					executionTimeout,
					maxDepth,
					transactionCount,
					solverTimeout,
					processTimeout,
				},
			});
		});
	});
}