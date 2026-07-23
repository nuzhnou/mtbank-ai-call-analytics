# WER evaluation

Model: `faster-whisper medium`, CPU INT8, Russian, VAD enabled, beam size 5.
References and hypotheses are lowercased, `ё` is mapped to `е`, speaker labels and punctuation are removed.

| File | Language confidence | WER | Processing time |
|---|---:|---:|---:|
| `call_credit_dialog.wav` | 100.0% | 4.66% | 53.50 s |
| `card_block_8khz.wav` | 100.0% | 0.00% | 17.23 s |
| `transfer_complaint.mp3` | 100.0% | 0.00% | 22.30 s |
| `card_delivery.ogg` | 100.0% | 1.28% | 20.29 s |
| `credit_early_repayment.wav` | 100.0% | 2.44% | 18.09 s |

**Macro-average WER: 1.68%.**

The dialogue is synthetic and clean; the 8 kHz sample measures telephone-band degradation. These figures do not represent production call-centre accuracy.
