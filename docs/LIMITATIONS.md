# Open risks

A prior Experimental workflow displayed “Input too long” on a user device. [V2 and the V1 rebuilds](V2.md) split arithmetic into shorter expressions. Successful execution remains unverified.

No Apple import, execution, memory, latency, timeout, acceleration or device performance result. Action identifiers and fields are inferred. In particular check text matching, absent dictionary keys, single-value lists, nested repeats, negative decimal substitution, locale, floor, sqrt, abs, exponentiation, random bounds and long expressions. Decimal formatting and automatic type conversions could change results. A parser or editor may reject large graphs.

Attention uses direct exponentiation without max shifting. Extreme scores can overflow or underflow. Output softmax is shifted, but tiny temperatures and finite random resolution limit it. Reference extreme softmax checks do not certify native arithmetic. File picker failures and malformed saved text depend on system behavior. Use documented selector values.

Training is small, highly repetitive and susceptible to memorization. Context positions beyond training lengths have little or no supervision. Transcript continuation simply prepends words. Unknowns can collapse unrelated prompts. Outputs are unreliable and unsuitable for decisions.
