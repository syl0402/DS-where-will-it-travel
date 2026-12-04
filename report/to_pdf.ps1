# Export the report PDF with Word: compact and update the table of contents, then save as PDF.
# Word opens a uniquely named temporary copy (avoids Word's "this file caused a serious error" prompt after an
# interrupted run); the updated copy then replaces the DOCX.
# Run from the project root: powershell -ExecutionPolicy Bypass -File report/to_pdf.ps1 [-Name where_will_it_travel_team_brief]
param([string]$Name = "where_will_it_travel_team_report")
$root = Split-Path -Parent $PSScriptRoot
$docx = Join-Path $root "report\$Name.docx"
$pdf = Join-Path $root "report\$Name.pdf"
$tmp = Join-Path $env:TEMP ("wwit_report_" + [guid]::NewGuid().ToString("N").Substring(0, 8) + ".docx")
Copy-Item $docx $tmp
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    Write-Output "opening"
    $doc = $word.Documents.Open($tmp, $false, $false, $false)
    Write-Output "opened"
    foreach ($id in -20, -21) {   # wdStyleTOC1, wdStyleTOC2: compact TOC lines
        $st = $doc.Styles.Item($id)
        $st.ParagraphFormat.SpaceBefore = $(if ($id -eq -20) { 1 } else { 0 })
        $st.ParagraphFormat.SpaceAfter = 0
        $st.ParagraphFormat.LineSpacingRule = 0
        $st.Font.Size = $(if ($id -eq -20) { 8.8 } else { 8.0 })
        $st.Font.Bold = ($id -eq -20)
    }
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    Write-Output "toc updated"
    $doc.Save()
    $doc.SaveAs2([string]$pdf, 17)
    Write-Output "exported"
    $pages = $doc.ComputeStatistics(2)
    Write-Output "pages: $pages"
    $doc.Close($false)
    Copy-Item $tmp $docx -Force
} finally {
    $word.Quit()
    Remove-Item $tmp -ErrorAction SilentlyContinue
}
