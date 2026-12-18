import {getInstalledCompilers} from "./compilerInventory.js";
import {detectPragmas} from "./versionDetector.js";
import {resolveBestCompiler} from "./versionResolver.js";

export async function resolveCompilerForFiles(filePaths, options = {})
{
	const [{installedVersions}, {detectedPragmas}] = await Promise.all([
		getInstalledCompilers(options),
		detectPragmas(filePaths),
	]);

	return resolveBestCompiler({
		detectedPragmas,
		installedVersions,
	});
}

export {getInstalledCompilers, detectPragmas, resolveBestCompiler};
