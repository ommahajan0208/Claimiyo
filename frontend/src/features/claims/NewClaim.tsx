import * as React from "react"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/common/Card"
import { Button } from "@/components/common/Button"
import { Input } from "@/components/common/Input"
import { Label } from "@/components/common/Label"
import { FileUploader } from "@/components/common/FileUploader"
import { claimService, type SubmitClaimPayload } from "@/services/api/claims"
import {
  Car,
  HeartPulse,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react"

import { useNavigate } from "react-router-dom"



export function NewClaim() {
  const navigate = useNavigate()
  const [claimType, setClaimType] = React.useState<"car" | "health">("car")
  const [loading, setLoading] = React.useState(false)
  const [success, setSuccess] = React.useState(false)
  const [error, setError] = React.useState("")

  const [formData, setFormData] = React.useState({
    policyNumber: "",
    description: "",
    amount: "",
  })

  const [damageImages, setDamageImages] = React.useState<File[]>([])
  const [documentImages, setDocumentImages] = React.useState<File[]>([])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError("")

    try {
      const payload: SubmitClaimPayload = {
        claim_type: claimType,
        policy_number: formData.policyNumber,
        description: formData.description,
        claim_amount: parseFloat(formData.amount),
        damage_images: damageImages,
        document_images: documentImages,
      }

      const response = await claimService.submitClaim(payload)
      console.log("Claim submitted successfully:", response)
      setSuccess(true)
    } catch (err: any) {
      console.error("Submission failed:", err)
      setError(
        err.response?.data?.detail || "Failed to submit claim. Please try again."
      )
    } finally {
      setLoading(false)
    }
  }

  const resetForm = () => {
    setSuccess(false)
    setFormData({ policyNumber: "", description: "", amount: "" })
    setDamageImages([])
    setDocumentImages([])
  }

  if (success) {
    return (
      <div className="flex items-center justify-center py-12">
        <Card className="w-full max-w-md bg-white/[0.02] border-white/10 backdrop-blur-md">
          <CardContent className="flex flex-col items-center space-y-4 p-6 text-center">
            <CheckCircle2 className="h-12 w-12 text-green-500" />
            <div className="space-y-2">
              <CardTitle className="text-2xl">
                Claim Submitted Successfully!
              </CardTitle>
              <CardDescription>
                Our AI agents are currently processing your claim. You can track
                the status in the Claim History section.
              </CardDescription>
            </div>
            <div className="flex w-full gap-4">
              <Button onClick={resetForm} variant="outline" className="w-full">
                Submit Another
              </Button>
              <Button className="w-full" onClick={() => navigate("/queue")}>
                View Queue
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {error && (
        <div
          className="rounded-lg border border-destructive bg-destructive/10 p-4 text-sm text-destructive-foreground flex items-start gap-3"
        >
          <AlertCircle className="h-5 w-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}
      <form 
        onSubmit={handleSubmit} 
        className="space-y-8"
      >
        <div>
          <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md">
            <CardHeader>
            <CardTitle>Domain</CardTitle>
            <CardDescription>
              Select the type of insurance claim to route to the correct AI
              specialist.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4">
              <Button
                type="button"
                variant={claimType === "car" ? "default" : "outline"}
                onClick={() => setClaimType("car")}
                className="flex h-auto flex-col items-center justify-center gap-2 p-6"
              >
                <Car className="h-8 w-8" />
                <span className="font-semibold">Auto Insurance</span>
              </Button>
              <Button
                type="button"
                variant={claimType === "health" ? "default" : "outline"}
                onClick={() => setClaimType("health")}
                className="flex h-auto flex-col items-center justify-center gap-2 p-6"
              >
                <HeartPulse className="h-8 w-8" />
                <span className="font-semibold">Health Insurance</span>
              </Button>
            </div>
          </CardContent>
        </Card>
        </div>

        <div>
        <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md">
          <CardHeader>
            <CardTitle>Claim Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="policy">Policy Number</Label>
                <Input
                  id="policy"
                  placeholder="e.g. AUTO-2024-12345"
                  className="border-white/15 placeholder:text-white/40"
                  required
                  value={formData.policyNumber}
                  onChange={(e) =>
                    setFormData({ ...formData, policyNumber: e.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="amount">Claim Amount ($)</Label>
                <Input
                  id="amount"
                  type="number"
                  min="1"
                  step="0.01"
                  placeholder="2500.00"
                  className="border-white/15 placeholder:text-white/40"
                  required
                  value={formData.amount}
                  onChange={(e) =>
                    setFormData({ ...formData, amount: e.target.value })
                  }
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="desc">Incident Description</Label>
              <textarea
                id="desc"
                className="flex min-h-[100px] w-full rounded-md border border-white/15 bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-white/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                placeholder="Describe what happened..."
                required
                value={formData.description}
                onChange={(e) =>
                  setFormData({ ...formData, description: e.target.value })
                }
              />
            </div>
          </CardContent>
        </Card>
        </div>

        <div>
        <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md">
          <CardHeader>
            <CardTitle>Evidence Upload</CardTitle>
            <CardDescription>
              Upload photos and documents. PDF medical bills will automatically
              be processed.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-2">
              <Label>Damage/Incident Photos</Label>
              <FileUploader
                onFilesSelected={setDamageImages}
                accept="image/jpeg,image/png,image/jpg"
                maxFiles={3}
                label="Upload Photos (JPEG, PNG)"
              />
            </div>

            <div className="space-y-2">
              <Label>
                Supporting Documents (Invoices, Police Reports, Medical Bills)
              </Label>
              <FileUploader
                onFilesSelected={setDocumentImages}
                accept="application/pdf,image/jpeg,image/png"
                maxFiles={3}
                label="Upload Documents (PDF, JPEG)"
              />
            </div>
          </CardContent>
          <CardFooter>
            <Button type="submit" size="lg" disabled={loading} className="ml-auto">
              {loading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Processing...
                </>
              ) : (
                "Submit to AI"
              )}
            </Button>
          </CardFooter>
        </Card>
        </div>
      </form>
    </div>
  )
}
