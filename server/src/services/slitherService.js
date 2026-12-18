import {spawn} from "child_process";
import path from "path";

export function runSlither(filePath, solcVersion = null)
{
	return new Promise((resolve, reject) => {
		const slitherBin = process.env.SLITHER_BIN || (process.platform === "win32" ? "slither.exe" : "slither");
		const venvBin = process.env.SLITHER_BIN ? path.dirname(process.env.SLITHER_BIN) : "";

		const env = {
			...process.env,
			PATH: venvBin ? `${venvBin}${path.delimiter}${process.env.PATH}` : process.env.PATH,
		};

		if (solcVersion)
		{
			env.SOLC_VERSION = solcVersion;
		}

		const childProcess = spawn(slitherBin, [filePath, "--json", "-"], {
			env,
			windowsHide: true,
		});

		let stdout = "";
		let stderr = "";

		childProcess.stdout.on("data", (data) => {
			stdout += data.toString();
		});

		childProcess.stderr.on("data", (data) => {
			stderr += data.toString();
		});

		childProcess.on("error", reject);

		childProcess.on("close", (code) => {
			try
			{
				const result = JSON.parse(stdout);

				resolve({
					success: code === 0,
					exitCode: code,
					data: result,
					error: stderr || null,
				});
			}
			catch
			{
				resolve({
					success: false,
					exitCode: code,
					error: stderr || stdout,
				});
			}
		});
	});
}