import { useRef, useState } from "react";

interface QueuedFile {
  name: string;
  size: string;
  progress: number;
  result: string | null;
  preview: string | null;
  processedPreview: string | null;
  width: number;
  height: number;
}

function formatSize(bytes: number) {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// Simple tiger detection simulation based on image analysis
function simulateTigerDetection(
  imageData: ImageData
): {
  isTiger: boolean;
  confidence: number;
  bbox: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
} | null {
  const { data, width, height } = imageData;

  // Convert to grayscale for simpler analysis
  const gray = new Uint8ClampedArray(width * height);

  for (let i = 0; i < width * height; i++) {
    const r = data[i * 4];
    const g = data[i * 4 + 1];
    const b = data[i * 4 + 2];

    // Grayscale conversion
    gray[i] = 0.299 * r + 0.587 * g + 0.114 * b;
  }

  // Simple heuristic:
  // look for regions with high contrast patterns
  // that might resemble tiger stripes.
  //
  // This is a simplified simulation.
  // In reality, you'd use the actual ML model.

  const sampleSize = Math.min(width, height) / 4;
  const step = Math.max(1, Math.floor(sampleSize / 4));

  let maxContrast = 0;
  let bestX = 0;
  let bestY = 0;

  for (let y = 0; y < height - sampleSize; y += step) {
    for (let x = 0; x < width - sampleSize; x += step) {
      let regionSum = 0;
      let regionSqSum = 0;
      let count = 0;

      for (let dy = 0; dy < sampleSize; dy++) {
        for (let dx = 0; dx < sampleSize; dx++) {
          const px = (y + dy) * width + (x + dx);
          const val = gray[px];

          regionSum += val;
          regionSqSum += val * val;
          count++;
        }
      }

      if (count > 0) {
        const mean = regionSum / count;
        const variance =
          regionSqSum / count - mean * mean;

        const contrast = Math.sqrt(variance);

        if (contrast > maxContrast) {
          maxContrast = contrast;
          bestX = x;
          bestY = y;
        }
      }
    }
  }

  // Convert contrast to confidence score
  const confidence = Math.min(
    0.95,
    Math.max(0.1, maxContrast / 128)
  );

  // Only return detection if confidence is above threshold
  if (confidence > 0.3) {
    // Add some randomness to make it more realistic
    const finalConfidence =
      confidence * (0.8 + Math.random() * 0.4);

    // Define bounding box
    const bboxWidth = sampleSize * 1.5;
    const bboxHeight = sampleSize * 1.5;

    const bboxX = Math.max(
      0,
      bestX - bboxWidth / 4
    );

    const bboxY = Math.max(
      0,
      bestY - bboxHeight / 4
    );

    return {
      isTiger: finalConfidence > 0.5,
      confidence: finalConfidence,
      bbox: {
        x: bboxX,
        y: bboxY,
        width: bboxWidth,
        height: bboxHeight,
      },
    };
  }

  return null;
}

// Process image with canvas
// and simulate detection
function processImageFile(
  file: File
): Promise<QueuedFile> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = () => {
      const img = new Image();

      img.onload = () => {
        // Create canvas for processing
        const canvas =
          document.createElement("canvas");

        const ctx = canvas.getContext("2d");

        if (!ctx) {
          reject(
            new Error(
              "Failed to get canvas context"
            )
          );
          return;
        }

        // Set canvas size to image size
        canvas.width = img.width;
        canvas.height = img.height;

        // Draw image
        ctx.drawImage(img, 0, 0);

        // Get image data for analysis
        const imageData = ctx.getImageData(
          0,
          0,
          img.width,
          img.height
        );

        // Simulate tiger detection
        const detection =
          simulateTigerDetection(imageData);

        // Create preview
        const previewCanvas =
          document.createElement("canvas");

        const previewCtx =
          previewCanvas.getContext("2d");

        if (!previewCtx) {
          reject(
            new Error(
              "Failed to get preview canvas context"
            )
          );
          return;
        }

        // Resize image for preview
        // We use a larger max width now because
        // the UI displays large tiles.
        const maxWidth = 800;

        const scale = Math.min(
          1,
          maxWidth / img.width
        );

        previewCanvas.width =
          img.width * scale;

        previewCanvas.height =
          img.height * scale;

        // Draw resized image
        previewCtx.drawImage(
          img,
          0,
          0,
          previewCanvas.width,
          previewCanvas.height
        );

        // Get preview as base64
        const previewBase64 =
          previewCanvas.toDataURL(
            "image/jpeg",
            0.85
          );

        // If tiger detected,
        // draw detection box
        let processedPreviewBase64 =
          previewBase64;

        if (
          detection &&
          detection.isTiger
        ) {
          const scaledBbox = {
            x: detection.bbox.x * scale,
            y: detection.bbox.y * scale,
            width:
              detection.bbox.width * scale,
            height:
              detection.bbox.height * scale,
          };

          // Detection box
          previewCtx.strokeStyle =
            "rgba(0, 255, 0, 0.9)";

          previewCtx.lineWidth = 4;

          previewCtx.strokeRect(
            scaledBbox.x,
            scaledBbox.y,
            scaledBbox.width,
            scaledBbox.height
          );

          // Detection label
          previewCtx.fillStyle =
            "rgba(0, 255, 0, 0.8)";

          previewCtx.font =
            "bold 18px Arial";

          previewCtx.textBaseline =
            "top";

          const label = `Tiger ${(
            detection.confidence * 100
          ).toFixed(1)}%`;

          const labelWidth =
            previewCtx.measureText(label)
              .width;

          const labelX =
            scaledBbox.x;

          const labelY = Math.max(
            0,
            scaledBbox.y - 28
          );

          previewCtx.fillRect(
            labelX,
            labelY,
            labelWidth + 14,
            26
          );

          previewCtx.fillStyle = "black";

          previewCtx.fillText(
            label,
            labelX + 7,
            labelY + 3
          );

          // Get processed preview
          processedPreviewBase64 =
            previewCanvas.toDataURL(
              "image/jpeg",
              0.85
            );
        }

        resolve({
          name: file.name,
          size: formatSize(file.size),
          progress: 100,

          result:
            detection &&
            detection.isTiger
              ? `Tiger detected · ${(
                  detection.confidence * 100
                ).toFixed(1)}% confidence`
              : "No tiger detected · image processed",

          preview: previewBase64,
          processedPreview:
            processedPreviewBase64,

          width: img.width,
          height: img.height,
        });
      };

      img.onerror = () =>
        reject(
          new Error("Failed to load image")
        );

      img.src = URL.createObjectURL(file);
    };

    reader.onerror = () =>
      reject(
        new Error("Failed to read file")
      );

    reader.readAsDataURL(file);
  });
}

export function UploadPanel() {
  const inputRef =
    useRef<HTMLInputElement>(null);

  const [dragging, setDragging] =
    useState(false);

  const [files, setFiles] =
    useState<QueuedFile[]>([]);

  async function enqueue(
    list: FileList | null
  ) {
    if (!list) return;

    const incoming = Array.from(list)
      .slice(0, 6);

    // Process each file
    const processedFiles =
      await Promise.all(
        incoming.map(async (file) => {
          try {
            return await processImageFile(
              file
            );
          } catch (error) {
            console.error(
              "Error processing file:",
              error
            );

            return {
              name: file.name,
              size: formatSize(file.size),
              progress: 100,
              result:
                "Error processing image",
              preview: null,
              processedPreview: null,
              width: 0,
              height: 0,
            };
          }
        })
      );

    // Add new files to beginning
    // and keep maximum of 8
    setFiles((prev) =>
      [
        ...processedFiles,
        ...prev,
      ].slice(0, 8)
    );
  }

  return (
    <aside className="w-full max-w-none">
      {/* =========================
          UPLOAD AREA
      ========================= */}
      <form
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={(e) => {
          e.preventDefault();
          setDragging(false);
        }}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);

          enqueue(e.dataTransfer.files);
        }}
        className={`
          w-full
          min-h-[190px]
          flex flex-col
          items-center
          justify-center
          rounded-2xl
          border-2
          ${
            dragging
              ? "border-emerald-500 bg-emerald-50"
              : "border-dashed border-gray-300 bg-gray-50"
          }
          transition-all
          cursor-pointer
          hover:border-gray-400
          hover:bg-gray-100
        `}
      >
        {/* Upload icon */}
        <div
          className="
            flex
            items-center
            justify-center
            w-12
            h-12
            rounded-xl
            bg-white
            border
            border-gray-200
            shadow-sm
            mb-4
          "
        >
          <svg
            className="h-6 w-6 text-gray-600"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
            />
          </svg>
        </div>

        <div className="flex flex-col items-center text-center">
          <div className="text-base font-semibold text-gray-800">
            Drop images here or{" "}
            <span
              onClick={() =>
                inputRef.current?.click()
              }
              className="
                text-indigo-600
                hover:text-indigo-700
                hover:underline
                cursor-pointer
              "
            >
              click to select
            </span>
          </div>

          <p className="text-sm text-gray-500 mt-2">
            PNG, JPG, JPEG · Max 8 files
          </p>
        </div>

        {/* Hidden file input */}
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".png,.jpg,.jpeg"
          onChange={(e) =>
            enqueue(e.target.files)
          }
          className="hidden"
        />

        {/* Browse button */}
        <button
          type="button"
          onClick={() =>
            inputRef.current?.click()
          }
          className="
            mt-5
            px-5
            py-2.5
            rounded-lg
            bg-indigo-600
            text-white
            text-sm
            font-semibold
            hover:bg-indigo-700
            transition-colors
            shadow-sm
          "
        >
          Browse Files
        </button>
      </form>

      {/* =========================
          QUEUE
      ========================= */}
      <div className="mt-8">
        {files.length > 0 ? (
          <>
            {/* Queue header */}
            <div
              className="
                flex
                items-center
                justify-between
                mb-5
              "
            >
              <div>
                <h3
                  className="
                    text-lg
                    font-semibold
                    text-gray-900
                  "
                >
                  Processed Images
                </h3>

                <p className="text-sm text-gray-500 mt-1">
                  {files.length} of 8 images
                </p>
              </div>

              <button
                type="button"
                onClick={() =>
                  setFiles([])
                }
                className="
                  px-3
                  py-2
                  text-sm
                  font-medium
                  text-gray-500
                  hover:text-gray-800
                  hover:bg-gray-100
                  rounded-lg
                  transition-colors
                "
              >
                Clear All
              </button>
            </div>

            {/* =========================
                IMAGE TILE GRID
            ========================= */}
            <div
              className="
                grid
                grid-cols-1
                sm:grid-cols-2
                xl:grid-cols-3
                2xl:grid-cols-4
                gap-6
                w-full
              "
            >
              {files.map(
                (file, index) => (
                  <div
                    key={
                      file.name +
                      index
                    }
                    className="
                      group
                      bg-white
                      rounded-2xl
                      border
                      border-gray-200
                      shadow-sm
                      hover:shadow-lg
                      hover:border-gray-300
                      transition-all
                      duration-200
                      overflow-hidden
                    "
                  >
                    {/* =================
                        IMAGE
                    ================= */}
                    <div
                      className="
                        relative
                        w-full
                        h-[280px]
                        sm:h-[260px]
                        lg:h-[280px]
                        bg-gray-100
                        overflow-hidden
                      "
                    >
                      {file.processedPreview ? (
                        <img
                          src={
                            file.processedPreview
                          }
                          alt={`Processed preview of ${file.name}`}
                          className="
                            w-full
                            h-full
                            object-cover
                            transition-transform
                            duration-300
                            group-hover:scale-[1.03]
                          "
                        />
                      ) : file.preview ? (
                        <img
                          src={file.preview}
                          alt={`Preview of ${file.name}`}
                          className="
                            w-full
                            h-full
                            object-cover
                          "
                        />
                      ) : (
                        <div
                          className="
                            flex
                            items-center
                            justify-center
                            h-full
                            text-gray-400
                            text-sm
                          "
                        >
                          No preview available
                        </div>
                      )}

                      {/* Image number */}
                      <div
                        className="
                          absolute
                          top-3
                          left-3
                          px-2.5
                          py-1
                          rounded-lg
                          bg-black/60
                          backdrop-blur-sm
                          text-white
                          text-xs
                          font-semibold
                        "
                      >
                        #{index + 1}
                      </div>

                      {/* Detection badge */}
                      {file.result &&
                        file.result.includes(
                          "Tiger detected"
                        ) && (
                          <div
                            className="
                              absolute
                              top-3
                              right-3
                              px-2.5
                              py-1
                              rounded-lg
                              bg-emerald-500/90
                              backdrop-blur-sm
                              text-white
                              text-xs
                              font-semibold
                            "
                          >
                            Tiger Detected
                          </div>
                        )}
                    </div>

                    {/* =================
                        CARD CONTENT
                    ================= */}
                    <div className="p-4">
                      {/* File name + size */}
                      <div
                        className="
                          flex
                          items-center
                          justify-between
                          gap-3
                          mb-3
                        "
                      >
                        <h4
                          className="
                            font-semibold
                            text-sm
                            text-gray-900
                            truncate
                          "
                          title={file.name}
                        >
                          {file.name}
                        </h4>

                        <span
                          className="
                            text-xs
                            text-gray-500
                            flex-shrink-0
                          "
                        >
                          {file.size}
                        </span>
                      </div>

                      {/* Progress bar */}
                      <div
                        className="
                          w-full
                          bg-gray-200
                          rounded-full
                          h-2
                          overflow-hidden
                        "
                      >
                        <div
                          className="
                            h-full
                            bg-emerald-600
                            rounded-full
                            transition-all
                            duration-500
                          "
                          style={{
                            width: `${file.progress}%`,
                          }}
                        />
                      </div>

                      {/* Progress text */}
                      <div
                        className="
                          flex
                          justify-between
                          items-center
                          mt-2
                        "
                      >
                        <p className="text-xs text-gray-500">
                          Processing
                        </p>

                        <p
                          className="
                            text-xs
                            font-medium
                            text-gray-700
                          "
                        >
                          {file.progress}%
                        </p>
                      </div>

                      {/* Detection result */}
                      {file.result && (
                        <div
                          className={`
                            mt-4
                            px-3
                            py-3
                            rounded-xl
                            text-sm
                            font-medium
                            ${
                              file.result.includes(
                                "Tiger detected"
                              )
                                ? "bg-emerald-50 text-emerald-700 border border-emerald-100"
                                : "bg-gray-50 text-gray-600 border border-gray-100"
                            }
                          `}
                        >
                          {file.result}
                        </div>
                      )}

                      {/* Remove button */}
                      <button
                        type="button"
                        onClick={() => {
                          setFiles(
                            (prev) =>
                              prev.filter(
                                (_, i) =>
                                  i !== index
                              )
                          );
                        }}
                        className="
                          mt-4
                          text-xs
                          font-medium
                          text-gray-400
                          hover:text-red-500
                          transition-colors
                        "
                      >
                        Remove image
                      </button>
                    </div>
                  </div>
                )
              )}
            </div>
          </>
        ) : (
          <div
            className="
              flex
              flex-col
              items-center
              justify-center
              py-16
              rounded-2xl
              border
              border-dashed
              border-gray-200
              bg-gray-50
            "
          >
            <div
              className="
                w-12
                h-12
                rounded-xl
                bg-white
                border
                border-gray-200
                flex
                items-center
                justify-center
                mb-3
              "
            >
              <svg
                className="
                  w-6
                  h-6
                  text-gray-400
                "
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 002 2v12a2 2 0 002 2z"
                />
              </svg>
            </div>

            <p
              className="
                text-sm
                font-medium
                text-gray-600
              "
            >
              No images in queue
            </p>

            <p
              className="
                text-xs
                text-gray-400
                mt-1
              "
            >
              Upload images to begin detection
            </p>
          </div>
        )}
      </div>
    </aside>
  );
}