# Opens the report in Microsoft Word, refreshes the table of contents and the figure/table lists,
# saves it, and exports a PDF next to it.  Usage:  powershell -File docs\update_fields.ps1
param([string]$Docx = "$PSScriptRoot\Agrichain_AI_Mini_Project_Report.docx")
$Docx = (Resolve-Path $Docx).Path
$Pdf = [IO.Path]::ChangeExtension($Docx, ".pdf")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Docx)
    for ($pass = 0; $pass -lt 2; $pass++) {
        $doc.Fields.Update() | Out-Null
        foreach ($t in $doc.TablesOfContents) { $t.Update() | Out-Null }
        $doc.Repaginate()
    }
    $doc.Save()
    $doc.ExportAsFixedFormat($Pdf, 17)   # 17 = PDF
    "pages: " + $doc.ComputeStatistics(2)
    $doc.Close(0)
    "saved $Docx"
    "pdf   $Pdf"
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
