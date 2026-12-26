export function normalizeFindings(slither, mythril)
{
	const findings = [];

	if (slither?.data?.results?.detectors)
	{
		for (const detector of slither.data.results.detectors)
		{
			findings.push({
				source: "slither",

				type: detector.check,
				severity: normalizeSeverity(detector.impact),

				confidence: normalizeConfidence(detector.confidence),

				description: detector.description,

				locations:
					detector.elements?.map((element) => ({
						name: element.name,
						type: element.type,
						sourceMapping: element.source_mapping,
					})) || [],
			});
		}
	}

	const mythrilIssues = mythril?.result?.issues;

	if (Array.isArray(mythrilIssues))
	{
		for (const issue of mythrilIssues)
		{
			findings.push({
				source: "mythril",

				type: issue["swc-id"] || issue.title || "unknown",

				severity: normalizeMythrilSeverity(issue.severity),

				confidence: null,

				description: issue.description,

				locations: [
					{
						function: issue.function,
						code: issue.code,
						line: issue.lineno,
					},
				],
			});
		}
	}

	return findings;
}

function normalizeSeverity(value)
{
	if (!value)
	{
		return "unknown";
	}

	return value.toLowerCase();
}

function normalizeConfidence(value)
{
	if (!value)
	{
		return null;
	}

	return value.toLowerCase();
}

function normalizeMythrilSeverity(value)
{
	if (!value)
	{
		return "unknown";
	}

	return value.toLowerCase();
}