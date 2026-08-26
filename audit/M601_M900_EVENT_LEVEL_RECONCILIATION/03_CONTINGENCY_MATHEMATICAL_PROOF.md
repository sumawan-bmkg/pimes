# Bukti Matematis Rekonsiliasi Denominator & Contingency Matrix

## 1. Pembuktian Rumus FAR, POD, Precision, dan CSI
Sesuai standar verifikasi ramalan cuaca/kebencanaan (Wilks, 2011; Jolliffe & Stephenson, 2012):

$$POD = \frac{TP}{TP + FN} = \frac{\text{Hits}}{\text{Total Positif Sebenarnya}}$$

$$FAR = \frac{FP}{TP + FP} = \frac{\text{False Alarms}}{\text{Total Peringatan yang Dikeluarkan}}$$

$$\text{Precision} = 1 - FAR = \frac{TP}{TP + FP} = \frac{\text{Hits}}{\text{Total Peringatan}}$$

$$CSI = \frac{TP}{TP + FP + FN} = \frac{\text{Hits}}{\text{Hits} + \text{False Alarms} + \text{Misses}}$$

### Pada Evaluated Target Primer ($M_w \ge 5.5$, $N=52$):
- $TP = 46$
- $FN = 6$
- $FP = 4$
- $TN = 44$
- **Total Gempa Positif Sebenarnya**: $N_P = TP + FN = 46 + 6 = 52$
- **Total Peringatan Dikeluarkan**: $N_{\text{alert}} = TP + FP = 46 + 4 = 50$
- **POD**: $\frac{46}{52} = 88.46\%$
- **FAR**: $\frac{4}{50} = 8.00\%$
- **Precision**: $\frac{46}{50} = 92.00\%$
- **CSI**: $\frac{46}{46 + 4 + 6} = \frac{46}{56} = 0.8214$

## 2. Garis Keturunan Populasi Gempa (Lineage Accounting)
1. **$1.817$ Raw Catalog**: Seluruh rekaman gempa bumi pada file `merge2026.csv` (1 Jan – 31 Agu 2026).
2. **$1.642$ Eligible $M_w \ge 4.0$**: Sebanyak $175$ event adalah gempa mikro $M < 4.0$ yang energinya di bawah noise floor ($1.642 + 175 = 1.817$).
3. **$595$ Observable $M_w \ge 4.0$**: Sebanyak $1.047$ event berada di luar jangkauan sensor (Red Zone / Laut Lepas $D > 250\text{ km}$) dan wajib ditahan otomatis (*Auto-Abstain*).
4. **$224$ Regional $M_w \ge 5.0$**: Seluruh gempa $M_w \ge 5.0$ dalam batas lempeng tektonik regional Indonesia.
5. **$105$ Observable $M_w \ge 5.0$**: Sebanyak $119$ event dari $224$ regional $M \ge 5.0$ berada di palung laut dalam $D > 250\text{ km}$ ($105 + 119 = 224$).
6. **$52$ Evaluated Mature Targets $M_w \ge 5.5$**: Target gempa merusak berkedalaman dangkal ($\le 70\text{ km}$) di zona terestrial/pesisir dengan ketersediaan baseline telemetri lengkap 14 hari.
