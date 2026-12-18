import fs from "fs";
import multer from "multer";
import path from "path";

const UPLOAD_DIR = "uploads/";
if (!fs.existsSync(UPLOAD_DIR)) {
	fs.mkdirSync(UPLOAD_DIR, {recursive: true});
}

const storage = multer.diskStorage({
	destination: UPLOAD_DIR,

	filename: (req, file, cb) => {
		const uniqueName = `${Date.now()}-${Math.round(Math.random() * 1e9)}${path.extname(file.originalname)}`;

		cb(null, uniqueName);
	},
});

export const multerConfig = {
	storage,

	limits: {
		fileSize: 1024 * 1024,
	},

	fileFilter: (req, file, cb) => {
		if (path.extname(file.originalname).toLowerCase() !== ".sol") {
			return cb(new Error("Only Solidity files are allowed"));
		}

		cb(null, true);
	},
};