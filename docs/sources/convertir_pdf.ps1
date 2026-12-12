# Met à jour le sommaire et convertit le rapport Word en PDF (nécessite Microsoft Word)
param([string]$Docx = "docs\Rapport_Projet8_Billetterie_LittoralExpress.docx")
$chemin = (Resolve-Path $Docx).Path
$pdf = [System.IO.Path]::ChangeExtension($chemin, ".pdf")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open($chemin)
$doc.TablesOfContents | ForEach-Object { $_.Update() }
$doc.Fields.Update() | Out-Null
$doc.Save()
$doc.SaveAs([ref]$pdf, [ref]17)
Write-Output ("Pages : " + $doc.ComputeStatistics(2))
$doc.Close()
$word.Quit()
Write-Output "PDF : $pdf"
