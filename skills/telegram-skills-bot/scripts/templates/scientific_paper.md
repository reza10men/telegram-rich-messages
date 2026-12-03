<!--
  Markdown syntax used in this template (documented in the skill's Markdown catalog):
  - Footnotes: [^ref_vaswani] with definition [^ref_vaswani]: ... at the end.
  - Marked/highlighted text: ==...== (e.g. ==خلاصه مقاله...==, ==۱۴,۵۰۰==).
  - LaTeX $...$ and $$...$$ (including \begin{bmatrix} matrices), GFM tables,
    task lists (- [x] / - [ ]), details/summary blocks.
  Do not remove this syntax — it is intentional; the validator does not currently
  check footnote / ==marked== rendering, so verify rendering in @RichTextDemoBot.
-->
# فرمولاسیون ریاضی و بهینه‌سازی توجه پراکنده در ترنسفورمرها

==خلاصه مقاله: بررسی الگوریتم Sparse-Attention با پیچیدگی $\mathcal{O}(N \sqrt{N})$ جهت پردازش پنجره زمینه میلیونی.==

---

## ۱. مدل ریاضی توجه استاندارد (Standard Attention)
در معماری استاندارد ترنسفورمر، ماتریس توجه به شکل زیر محاسبه می‌شود:

$$
\text{Attention}(Q, K, V) = \operatorname{softmax}\left(\frac{Q K^T}{\sqrt{d_k}} + M_{\text{mask}}\right) V
$$

که در آن $Q, K, V \in \mathbb{R}^{N \times d}$ ماتریس‌های کوئری، کلید و مقدار هستند[^ref_vaswani].

### فرمولاسیون فشرده‌سازی برداری
برای کاهش هزینه محاسباتی، ماتریس تبدیل تنک با نگاشت خطی بازنویسی می‌شود:

$$
\begin{bmatrix}
q_1 \\
q_2 \\
\vdots \\
q_N
\end{bmatrix}
\times
\begin{bmatrix}
k_1^T & k_2^T & \dots & k_N^T
\end{bmatrix}
=
\begin{bmatrix}
A_{11} & A_{12} & \dots & A_{1N} \\
A_{21} & A_{22} & \dots & A_{2N} \\
\vdots & \vdots & \ddots & \vdots \\
A_{N1} & A_{N2} & \dots & A_{NN}
\end{bmatrix}
$$

---

## ۲. بنچمارک مقایسه‌ای سرعت و حافظه

| مدل معماری | پیچیدگی زمانی | مصرف VRAM در کانتکست 128k | توان پردازش (Tokens/s) |
| :--- | :---: | :---: | ---: |
| **Dense Full-Attention** | $\mathcal{O}(N^2)$ | ۴۲ گیگابایت | ۲,۴۰۰ |
| **FlashAttention-3** | $\mathcal{O}(N^2)$ | ۱۸ گیگابایت | ۸,۹۰۰ |
| **Proposed Sparse-X** | $\mathcal{O}(N \sqrt{N})$ | **۶.۲ گیگابایت** | ==۱۴,۵۰۰== |

---

## ۳. الگوریتم و پیاده‌سازی گام‌به‌گام
- [x] پیاده‌سازی کرنل سفارشی در سطح CUDA Triton
- [x] تست همگرایی گرادیان روی دیتاست FineWeb
- [ ] استقرار سرور استنتاج TensorRT-LLM

<details open>
<summary>🔬 <b>مشاهده اثبات قضیه کران خطای تقریبی</b></summary>

اگر ماتریس $P$ عملگر تصویر پراکنده باشد، کران خطای ریداکشن نرم فشرده طبق نامساوی چبیشف برابر با $\|P(A) - A\|_F \le \epsilon \sqrt{k}$ خواهد بود.
</details>

[^ref_vaswani]: Vaswani et al., "Attention Is All You Need", NeurIPS 2017.
