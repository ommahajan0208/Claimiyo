import * as React from "react"
import { UploadCloud, File, X } from "lucide-react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/common/Button"

export interface FileUploaderProps {
  onFilesSelected: (files: File[]) => void
  maxFiles?: number
  accept?: string
  className?: string
  label?: string
}

export function FileUploader({
  onFilesSelected,
  maxFiles = 5,
  accept = "image/*,application/pdf",
  className,
  label = "Upload Files",
}: FileUploaderProps) {
  const [dragActive, setDragActive] = React.useState(false)
  const [selectedFiles, setSelectedFiles] = React.useState<File[]>([])
  const inputRef = React.useRef<HTMLInputElement>(null)

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true)
    } else if (e.type === "dragleave") {
      setDragActive(false)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFiles(Array.from(e.dataTransfer.files))
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault()
    if (e.target.files && e.target.files[0]) {
      handleFiles(Array.from(e.target.files))
    }
  }

  const handleFiles = (files: File[]) => {
    const newFiles = [...selectedFiles, ...files].slice(0, maxFiles)
    setSelectedFiles(newFiles)
    onFilesSelected(newFiles)
  }

  const removeFile = (index: number) => {
    const newFiles = selectedFiles.filter((_, i) => i !== index)
    setSelectedFiles(newFiles)
    onFilesSelected(newFiles)
  }

  return (
    <div className={cn("w-full", className)}>
      <div
        className={cn(
          "relative flex flex-col items-center justify-center w-full h-48 border-2 border-dashed rounded-xl transition-colors cursor-pointer",
          dragActive
            ? "border-primary bg-primary/10"
            : "border-muted-foreground/25 hover:bg-accent"
        )}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          multiple={maxFiles > 1}
          accept={accept}
          onChange={handleChange}
          className="hidden"
        />
        <div className="flex flex-col items-center gap-2 text-muted-foreground">
          <UploadCloud
            className={cn("w-10 h-10", dragActive && "text-primary")}
          />
          <p className="text-sm font-semibold">
            <span className="text-primary">Click to upload</span> or drag and
            drop
          </p>
          <p className="text-xs">{label}</p>
        </div>
      </div>

      {selectedFiles.length > 0 && (
          <div className="mt-4 space-y-2">
            {selectedFiles.map((file, i) => (
              <div
                key={`${file.name}-${i}`}
                className="flex items-center justify-between p-2 pl-3 pr-2 bg-background border rounded-lg"
              >
                <div className="flex items-center space-x-3 overflow-hidden">
                  <File className="w-5 h-5 text-primary flex-shrink-0" />
                  <span className="text-sm font-medium truncate">
                    {file.name}
                  </span>
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={(e) => {
                    e.stopPropagation()
                    removeFile(i)
                  }}
                >
                  <X className="w-4 h-4" />
                </Button>
              </div>
            ))}
          </div>
      )}
    </div>
  )
}
