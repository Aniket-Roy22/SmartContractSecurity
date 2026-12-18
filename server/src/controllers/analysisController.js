import fs from "fs/promises";
import {resolveCompilerForFiles} from "../services/compiler/index.js";
import {runSlither} from "../services/slitherService.js";
// import {runMythril} from "../services/mythrilService.js";
import {CompilerResolutionError} from "../utils/compilerError.js";
import {normalizeFindings} from "../utils/normalizeFindings.js";

export async function analyzeContract(req, res)
{
	let filePath;

	try
	{
		if (!req.file)
		{
			return res.status(400).json({
				message: "CONTRACT_NOT_UPLOADED",
			});
		}

		filePath = req.file.path;

		console.log(`Analyzing ${req.file.originalname}`);

		const sourceCode = await fs.readFile(filePath, "utf8");

		const {resolvedVersion} = await resolveCompilerForFiles([filePath]);
		const slitherResult = await runSlither(filePath, resolvedVersion);
		// const mythrilResult = await runMythril(filePath);
		const mythrilResult = null;

		const findings = normalizeFindings(slitherResult, mythrilResult);

		res.json({
			contract: {
				filename: req.file.originalname,
				sourceCode,
				compilerVersion: resolvedVersion,
			},

			analysis: {
				slither: slitherResult,
				mythril: mythrilResult,
			},

			findings,
		});
	}
	catch (error)
	{
		console.error(error);

		if (error instanceof CompilerResolutionError)
		{
			return res.status(422).json({
				message: error.message,
				code: error.code,
				details: error.details,
			});
		}

		res.status(500).json({
			message: "CONTRACT_ANALYSIS_FAILED",
			error: error.message,
		});
	}
	finally
	{
		if (filePath)
		{
			await fs.rm(filePath, {
				force: true,
			});
		}
	}
}