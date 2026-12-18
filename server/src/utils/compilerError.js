export class CompilerResolutionError extends Error
{
	constructor(message, code, details = {})
	{
		super(message);
		this.name = "CompilerResolutionError";
		this.code = code;
		this.details = details;
	}
}