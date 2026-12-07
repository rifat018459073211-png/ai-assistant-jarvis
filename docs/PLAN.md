# JARVIS পরিকল্পনা

## গঠন
Android অ্যাপ (শুধু ইন্টারফেস) → Backend (Python) → Gemini API ও আলাদা মডিউল।

## ধাপসমূহ
1. **ধাপ ১ (এখন):** টেক্সট চ্যাট + সহজ স্মৃতি + অনুমতির ব্যবস্থা + APK বিল্ড
2. **ধাপ ২:** AgentMemory দিয়ে দীর্ঘমেয়াদি স্মৃতি (`backend/modules/memory/` এর ভেতরটা বদলানো হবে)
3. **ধাপ ৩:** Browser Use (`backend/modules/browser/`), প্রতিটি ধাপে `approvals.ask()` বাধ্যতামূলক
4. **ধাপ ৪:** Scientific ও Cybersecurity Skills (শুধু প্রতিরক্ষামূলক অংশ), Diagram Design
5. **ধাপ ৫:** ভয়েস ও অ্যাপের ডিজাইন
6. **পরে (ঐচ্ছিক):** OpenViking (AGPL-3.0, নিজের ব্যবহারে সমস্যা নেই), Awesome Harness Engineering (শুধু পড়ার রিসোর্স)

## নতুন মডিউল যোগ করার নিয়ম
- প্রতিটি মডিউল `backend/modules/<নাম>/` ফোল্ডারে থাকবে।
- যোগ করার আগে রিপোর লাইসেন্স ও নির্ভরতা পরীক্ষা করা হবে।
- সংবেদনশীল কাজের আগে `await approvals.ask("কাজ", "বিস্তারিত")` ডাকা হবে।
