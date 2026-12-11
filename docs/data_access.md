# Data access and release boundary

EchoLifeBench uses four public source datasets and one institutional fetal
cohort. This repository does not redistribute source images or videos.

| Dataset | Public code support | Image distribution in this repository |
|---|---|---|
| CAMUS | scoring schema and task identifiers | no; obtain from the source provider |
| EchoNet-Dynamic | scoring schema and task identifiers | no; obtain from the source provider |
| EchoNet-LVH | scoring schema and task identifiers | no; obtain from the source provider |
| EchoNet-Pediatric | scoring schema and task identifiers | no; obtain from the source provider |
| Fetal-WCSUH | scoring schema only | no; institutional access restrictions apply |

The `examples/` directory contains invented records solely for software tests
and interface demonstration. They are not sampled from any patient, source
dataset, model response, or benchmark reference answer.

Do not open a pull request containing clinical images, DICOM metadata, patient
identifiers, private item manifests, model-provider credentials, or restricted
dataset files. Contact the corresponding dataset provider for access terms.
