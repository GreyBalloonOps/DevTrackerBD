/* Red flags: map filter, detail-card box and Insights cards. Flags are computed by scrapers/build_flags.py ("fl" on each work).
   Uses globals from index.html and insights.js (state, current, t, tf, num, money, esc, $, groupBy, barRows, flagRows, median). */
const RF_CODES=['sb','esb','lw','sd','dm','hi','lo','rt','ra'];
const NOTE_CODES=['pe','nb','pt','pa','rc','af','ax','ac'];
const RSTR={
 en:{rf:'Red flags',rf_any:'Any red flag',
  rf_sb:'Single bid',rf_sb_why:'Only one bid was received on an open or limited tender. It can mean a small market or little interest, but it is also a common sign that competition was restricted.',
  rf_esb:'One responsive bid',rf_esb_why:'Several tenders were submitted but only one was found responsive, so in effect there was a single bidder. Rejections can be justified (missing documents, prices outside the allowed band), but rejecting all but one bidder is also a known way to steer a contract.',
  rf_lw:'Wins more lotteries than chance allows',rf_lw_why:'Limited tenders for works are decided by lottery among bidders who all quote 95% of the estimate. This contractor won {k} of this office\'s lotteries in one financial year. Even if it had entered every one of them, a fair draw would give about {e} wins; {k} or more would happen less than once in {p} tries. Bid counts on e-GP can be wrong, and a contractor may trade under several names, but a result this unlikely is worth checking.',
  rf_sd:'Many awards on one day',rf_sd_why:'This contractor got 5 or more awards from the same office on the same day (limited tenders are not counted, because their lotteries are often drawn in batches). A large job split into smaller packages can cause this.',
  rf_dm:'Dominant contractor',rf_dm_why:'This contractor holds {p}% of the contract value awarded by this office (offices with at least 20 priced contracts).',
  rf_hi:'Price over twice the plan',rf_hi_why:'The contract price is more than twice the estimate in the annual procurement plan, on a tender with no legal price band (open tenders before December 2016 or after September 2025, donor-financed packages, goods). Often a typo in the plan or the award, or a package that grew. The plan estimate is not the official estimate set at tender time, which e-GP does not publish. Check the e-GP page.',
  rf_lo:'Price under half the plan',rf_lo_why:'The contract price is less than half the planned estimate, on a tender with no legal price band. Often a typo or a package split into parts. Very low prices can also mean work that is hard to finish. The plan estimate is not the official estimate set at tender time.',
  nt_box:'Data notes',nt_boxNote:'Notes about the record, not warning signs.',
  nt_pe:'Plan estimate does not match',nt_pe_why:'The contract price is more than twice or under half the annual-plan estimate. This tender had a legal price band (within 5% of the official estimate for limited tenders, within 10% for open tenders from December 2016 to September 2025), so the plan figure cannot have been the official estimate: the package was probably changed or re-estimated, or a figure was mistyped.',
  nt_pt:'From the BPPA citizen portal',nt_pt_why:'e-GP has no public page for this tender; it is listed only on the procurement authority\'s citizen portal, which copies e-GP\'s records (last copied 20 July 2026). Most such tenders are limited tenders. Where the portal has no contract for it and the tender is more than three months older than that copy, it is shown as a round that ended without a contract. Its publication date is estimated from neighbouring tender numbers, and there is no bid count.',
  nt_pa:'Award from the BPPA citizen portal',nt_pa_why:'e-GP\'s public award search does not list a contract for this tender, but the procurement authority\'s citizen portal does. The contractor, price and date come from the portal. There is no bid count.',
  nt_rc:'Stretch may be at the other end of the road',nt_rc_why:'RHD\'s two road-line layers count chainage from different ends or starting points for this road, so the stretch drawn here may belong elsewhere on the same road. The road itself is right; check the chainage in the tender title.',
  nt_af:'Place matched by a different spelling',nt_af_why:'The place named in the title is spelled differently from its name on OpenStreetMap (for example Boroitala and Boroikhali). It was checked by hand, but a similar name can belong to another place.',
  nt_ax:'Place in another district',nt_ax_why:'RHD\'s ferry offices file ghats in several districts under their own district, so this work is shown at a ghat outside the district on its record.',
  nt_ac:'Ferry no longer runs',nt_ac_why:'This ferry has since been replaced by a bridge. The work is shown at the old crossing or at the bridge that replaced it.',
  nt_nb:'No bid count',nt_nb_why:'The award page on e-GP does not show how many tenders were received. e-GP\'s newer award pages, used for nearly all 2026 awards, leave it out. So this work cannot be checked for a single bid.',
  rf_box:'Red flags',rf_boxNote:'A red flag is a lead to check, not proof of wrongdoing.',
  rf_sum:'Red flags',rf_sumSub:'Works that match a warning sign used in procurement monitoring. Tap a row to show those works on the map.',
  rf_sumStat:'{n} of {m} works ({p}%) have at least one red flag, worth {v}. {k} have two or more.',
  rf_two:'Works with two or more flags',
  rf_price:'Prices set at a fixed share of the estimate',rf_priceSub:'Works contracts only: price compared with the estimate in the annual procurement plan. The official estimate set at tender time, which the rules refer to, is not published, so a price can differ from the plan for ordinary reasons.',
  rf_priceStat:'{p}% of contracts with a planned estimate are priced at exactly 90%, 95% or 100% of it.',
  rf_at95:'Exactly 95%',rf_at90:'Exactly 90%',rf_at100:'Exactly 100%',rf_other:'Any other price',rf_medBids:'median {n} bids',
  rf_priceNote:'These clusters follow from the procurement rules. Limited tenders for works must quote within 5% of the official estimate, which is published with the tender (Public Procurement Act 2006, section 32(1)(a)(iii), since the 2009 amendments), and ties are decided by lottery, so most bidders quote the 95% floor. Open tenders for national works had a 10% band (section 31(3), added in 2016 and applied from December 2016; not for World Bank or ADB financed packages), which made 90% the floor; the Public Procurement Rules 2025 removed it for tenders from 28 September 2025, and open-tender prices have spread out since. Contracts at exactly 100% of the estimate with a single bid ({n} here) had no price competition at all.',
  rf_idle:'Planned but never tendered',rf_idleSub:'Open and limited-tender packages in annual procurement plans whose financial year ended at least six months ago, with no matching tender found.',
  rf_idleStat:'{n} packages planned at {v} have no tender on record.',
  rf_idleNote:'A missing match can also mean the tender used a different package number, came from another office, or was not on e-GP. Treat these as leads.',
  rf_loading:'Loading…',rf_pkgs:'packages',
  rf_rt:'Tendered 3+ times',rf_rt_why:'This is attempt {n} at this work: earlier tenders ended without a contract (re-tendered, rejected or cancelled) or their contract was terminated. One failed round is common, usually for lack of responsive bids. Repeated failed rounds can also be used to wait for a preferred bidder or to move to a less open method.',
  rf_ra:'Awarded again',rf_ra_why:'A contract for this annual-plan package had already been awarded, and the work was awarded again. The first contract may have been terminated or the package split, but it can also mean the same work was contracted twice. Check both e-GP pages.',
  rf_earlier:'Earlier attempts',rf_later:'Tendered again as',rf_attempt:'attempt {n}',
  rf_rtSum:'Works tendered more than once',rf_rtSub:'Works whose earlier tender ended without a contract. Links come from e-GP\'s own re-tender record where it exists, otherwise from office, plan package and title. One re-tender is routine; only works on their third attempt or later are red-flagged.',
  rf_rtStat:'{n} works ({p}%) needed more than one tender; {k} needed three or more.',rf_rtRate:'Share needing another tender, by agency',
  rf_rtMost:'Most attempts',rf_raList:'Plan packages awarded again',
  rf_rtNote:'Where e-GP gives no re-tender record, links are made from titles, so a work whose title changed between rounds may be missed, and two near-identical works can be linked by mistake.'},
 bn:{rf:'সতর্ক সংকেত',rf_any:'যেকোনো সতর্ক সংকেত',
  rf_sb:'একক দরপত্র',rf_sb_why:'উন্মুক্ত বা সীমিত দরপত্রে মাত্র একটি দরপত্র জমা পড়েছে। ছোট বাজার বা কম আগ্রহের কারণে এমন হতে পারে, তবে এটি প্রতিযোগিতা সীমিত হওয়ারও একটি পরিচিত লক্ষণ।',
  rf_esb:'একটিমাত্র গ্রহণযোগ্য দরপত্র',rf_esb_why:'একাধিক দরপত্র জমা পড়েছে, কিন্তু মাত্র একটি গ্রহণযোগ্য বিবেচিত হয়েছে, অর্থাৎ কার্যত একজন দরদাতা ছিলেন। বাতিলের যৌক্তিক কারণ থাকতে পারে (কাগজপত্রের ঘাটতি, অনুমোদিত সীমার বাইরে দর), তবে একজন ছাড়া সবাইকে বাদ দেওয়া চুক্তি নির্দিষ্ট দিকে নেওয়ার একটি পরিচিত উপায়ও।',
  rf_lw:'সম্ভাবনার চেয়ে বেশি লটারি জয়',rf_lw_why:'কার্যের সীমিত দরপত্র লটারিতে নিষ্পত্তি হয়, যেখানে সব দরদাতা প্রাক্কলনের ৯৫% দর দেন। এই ঠিকাদার এক অর্থবছরে এই অফিসের {k} টি লটারি জিতেছেন। সবগুলোতে অংশ নিলেও ন্যায্য লটারিতে প্রায় {e} টি জেতার কথা; {k} বা তার বেশি জয় {p} বারে একবারেরও কম ঘটে। ই-জিপির দরপত্র সংখ্যা ভুল হতে পারে, আর একই ঠিকাদার একাধিক নামে কাজ করতে পারেন, তবে এত অসম্ভাব্য ফল যাচাইযোগ্য।',
  rf_sd:'একই দিনে অনেক কার্যাদেশ',rf_sd_why:'এই ঠিকাদার একই অফিস থেকে একই দিনে ৫ বা ততোধিক কার্যাদেশ পেয়েছেন (সীমিত দরপত্র গণনার বাইরে, কারণ সেগুলোর লটারি প্রায়ই একসাথে হয়)। বড় কাজকে ছোট প্যাকেজে ভাগ করার কারণে এমন হতে পারে।',
  rf_dm:'প্রভাবশালী ঠিকাদার',rf_dm_why:'এই অফিসের দেওয়া চুক্তিমূল্যের {p}% এই ঠিকাদারের হাতে (অন্তত ২০টি মূল্যসহ চুক্তি থাকা অফিস)।',
  rf_hi:'পরিকল্পনার দ্বিগুণের বেশি দাম',rf_hi_why:'চুক্তিমূল্য বার্ষিক ক্রয় পরিকল্পনার প্রাক্কলনের দ্বিগুণের বেশি, এমন দরপত্রে যেখানে আইনি দরসীমা ছিল না (ডিসেম্বর ২০১৬ এর আগে বা সেপ্টেম্বর ২০২৫ এর পরের উন্মুক্ত দরপত্র, দাতা-অর্থায়িত প্যাকেজ, পণ্য)। প্রায়ই পরিকল্পনা বা কার্যাদেশে টাইপের ভুল, অথবা প্যাকেজ বড় হয়েছে। পরিকল্পনার প্রাক্কলন দরপত্রের সময়ের দাপ্তরিক প্রাক্কলন নয়, যা ই-জিপি প্রকাশ করে না। ই-জিপি পাতা দেখুন।',
  rf_lo:'পরিকল্পনার অর্ধেকের কম দাম',rf_lo_why:'চুক্তিমূল্য পরিকল্পিত প্রাক্কলনের অর্ধেকের কম, এমন দরপত্রে যেখানে আইনি দরসীমা ছিল না। প্রায়ই টাইপের ভুল বা প্যাকেজ ভাগ হওয়ার কারণে। খুব কম দাম কাজ শেষ করা কঠিন হওয়ারও ইঙ্গিত হতে পারে। পরিকল্পনার প্রাক্কলন দরপত্রের সময়ের দাপ্তরিক প্রাক্কলন নয়।',
  nt_box:'তথ্য সংক্রান্ত টীকা',nt_boxNote:'রেকর্ড সম্পর্কে টীকা, সতর্ক সংকেত নয়।',
  nt_pe:'পরিকল্পনার প্রাক্কলনের সাথে মেলে না',nt_pe_why:'চুক্তিমূল্য বার্ষিক পরিকল্পনার প্রাক্কলনের দ্বিগুণের বেশি বা অর্ধেকের কম। এই দরপত্রে আইনি দরসীমা ছিল (সীমিত দরপত্রে দাপ্তরিক প্রাক্কলনের ৫% এর মধ্যে, ডিসেম্বর ২০১৬ থেকে সেপ্টেম্বর ২০২৫ পর্যন্ত উন্মুক্ত দরপত্রে ১০% এর মধ্যে), তাই পরিকল্পনার অংকটি দাপ্তরিক প্রাক্কলন হতে পারে না: সম্ভবত প্যাকেজ বদলেছে, নতুন প্রাক্কলন হয়েছে, বা অংক ভুল লেখা হয়েছে।',
  nt_pt:'বিপিপিএ সিটিজেন পোর্টাল থেকে',nt_pt_why:'এই দরপত্রের কোনো উন্মুক্ত ই-জিপি পাতা নেই; এটি শুধু ক্রয় কর্তৃপক্ষের সিটিজেন পোর্টালে আছে, যা ই-জিপির তথ্য অনুলিপি করে (সর্বশেষ ২০ জুলাই ২০২৬)। এমন দরপত্রের বেশিরভাগই সীমিত দরপত্র। পোর্টালে চুক্তি না থাকলে এবং দরপত্রটি ওই অনুলিপির তিন মাসের বেশি আগের হলে, এটিকে চুক্তি ছাড়া শেষ হওয়া দফা হিসেবে দেখানো হয়েছে। প্রকাশের তারিখ পাশের দরপত্র নম্বর থেকে আনুমানিক, আর দরপত্র সংখ্যা নেই।',
  nt_pa:'বিপিপিএ সিটিজেন পোর্টাল থেকে কার্যাদেশ',nt_pa_why:'ই-জিপির উন্মুক্ত কার্যাদেশ অনুসন্ধানে এই দরপত্রের চুক্তি নেই, কিন্তু ক্রয় কর্তৃপক্ষের সিটিজেন পোর্টালে আছে। ঠিকাদার, মূল্য ও তারিখ পোর্টাল থেকে নেওয়া। দরপত্র সংখ্যা নেই।',
  nt_rc:'অংশটি সড়কের অন্য প্রান্তে হতে পারে',nt_rc_why:'এই সড়কের জন্য সওজের দুটি রেখা-স্তর চেইনেজ ভিন্ন প্রান্ত বা ভিন্ন শুরুর বিন্দু থেকে গোনে, তাই এখানে আঁকা অংশটি একই সড়কের অন্য জায়গার হতে পারে। সড়কটি ঠিক আছে; দরপত্রের শিরোনামে চেইনেজ দেখুন।',
  nt_af:'ভিন্ন বানানে স্থান মেলানো',nt_af_why:'শিরোনামের স্থানের নাম ওপেনস্ট্রিটম্যাপের নাম থেকে ভিন্ন বানানে লেখা (যেমন বরইতলা ও বরইখালী)। হাতে যাচাই করা হয়েছে, তবে কাছাকাছি নাম অন্য জায়গারও হতে পারে।',
  nt_ax:'অন্য জেলার স্থান',nt_ax_why:'সওজের ফেরি অফিসগুলো কয়েক জেলার ঘাট নিজেদের জেলার অধীনে দেখায়, তাই কাজটি রেকর্ডের জেলার বাইরের একটি ঘাটে দেখানো হয়েছে।',
  nt_ac:'ফেরি আর চলে না',nt_ac_why:'এই ফেরির জায়গায় এখন সেতু হয়েছে। কাজটি পুরনো পারাপারের স্থানে বা তার জায়গায় তৈরি সেতুতে দেখানো হয়েছে।',
  nt_nb:'দরপত্র সংখ্যা নেই',nt_nb_why:'ই-জিপির কার্যাদেশ পাতায় কতটি দরপত্র জমা পড়েছিল তা দেখানো হয়নি। ই-জিপির নতুন কার্যাদেশ পাতা, যা প্রায় সব ২০২৬ সালের কার্যাদেশে ব্যবহৃত, এটি বাদ দেয়। তাই এই কাজে একক দরপত্র যাচাই করা যায় না।',
  rf_box:'সতর্ক সংকেত',rf_boxNote:'সতর্ক সংকেত যাচাইয়ের সূত্র, অনিয়মের প্রমাণ নয়।',
  rf_sum:'সতর্ক সংকেত',rf_sumSub:'ক্রয় তদারকিতে ব্যবহৃত সতর্ক লক্ষণের সাথে মেলে এমন কাজ। ম্যাপে দেখতে সারিতে চাপুন।',
  rf_sumStat:'{m} টি কাজের মধ্যে {n} টিতে ({p}%) অন্তত একটি সতর্ক সংকেত আছে, মূল্য {v}। {k} টিতে দুই বা ততোধিক।',
  rf_two:'দুই বা ততোধিক সংকেতযুক্ত কাজ',
  rf_price:'প্রাক্কলনের নির্দিষ্ট অংশে দাম',rf_priceSub:'শুধু কার্যের চুক্তি: বার্ষিক ক্রয় পরিকল্পনার প্রাক্কলনের তুলনায় চুক্তিমূল্য। বিধিতে উল্লিখিত দরপত্রের সময়ের দাপ্তরিক প্রাক্কলন প্রকাশিত নয়, তাই সাধারণ কারণেও দাম পরিকল্পনা থেকে ভিন্ন হতে পারে।',
  rf_priceStat:'পরিকল্পিত প্রাক্কলন জানা চুক্তির {p}% এর দাম প্রাক্কলনের ঠিক ৯০%, ৯৫% বা ১০০%।',
  rf_at95:'ঠিক ৯৫%',rf_at90:'ঠিক ৯০%',rf_at100:'ঠিক ১০০%',rf_other:'অন্য যেকোনো দাম',rf_medBids:'মধ্যম {n} টি দরপত্র',
  rf_priceNote:'এই গুচ্ছগুলো ক্রয় বিধির ফল। সীমিত দরপত্রে কার্যের দর দরপত্রের সাথে প্রকাশিত দাপ্তরিক প্রাক্কলনের ৫% এর মধ্যে হতে হয় (পাবলিক প্রকিউরমেন্ট আইন ২০০৬, ধারা ৩২(১)(ক)(ই), ২০০৯ সালের সংশোধনী থেকে), আর সমান দরে লটারি হয়, তাই অধিকাংশ দরদাতা ৯৫% দেন। জাতীয় কার্যের উন্মুক্ত দরপত্রে ১০% সীমা ছিল (ধারা ৩১(৩), ২০১৬ সালে যুক্ত, ডিসেম্বর ২০১৬ থেকে প্রয়োগ; বিশ্বব্যাংক বা এডিবি অর্থায়িত প্যাকেজে নয়), তাই ৯০% ছিল সর্বনিম্ন; পাবলিক প্রকিউরমেন্ট বিধিমালা ২০২৫ ২৮ সেপ্টেম্বর ২০২৫ থেকে এই সীমা তুলে দিয়েছে, এরপর উন্মুক্ত দরপত্রের দাম ছড়িয়ে পড়েছে। একক দরপত্রে প্রাক্কলনের ঠিক ১০০% দামের চুক্তিতে ({n} টি) কোনো দামের প্রতিযোগিতাই হয়নি।',
  rf_idle:'পরিকল্পিত, কিন্তু দরপত্র হয়নি',rf_idleSub:'বার্ষিক ক্রয় পরিকল্পনার উন্মুক্ত ও সীমিত দরপত্রের প্যাকেজ, যাদের অর্থবছর অন্তত ছয় মাস আগে শেষ হয়েছে, কিন্তু মিলে যাওয়া দরপত্র পাওয়া যায়নি।',
  rf_idleStat:'{v} প্রাক্কলিত {n} টি প্যাকেজের কোনো দরপত্রের রেকর্ড নেই।',
  rf_idleNote:'মিল না পাওয়ার অর্থ এটাও হতে পারে যে দরপত্রে ভিন্ন প্যাকেজ নম্বর ছিল, অন্য অফিস থেকে এসেছে, বা ই-জিপিতে ছিল না। এগুলো যাচাইয়ের সূত্র।',
  rf_loading:'লোড হচ্ছে…',rf_pkgs:'প্যাকেজ',
  rf_rt:'৩ বা ততোধিকবার দরপত্র',rf_rt_why:'এটি এই কাজের {n} নম্বর চেষ্টা: আগের দরপত্র চুক্তি ছাড়াই শেষ হয়েছে (পুনঃদরপত্র, প্রত্যাখ্যাত বা বাতিল) অথবা চুক্তি সমাপ্ত (টার্মিনেট) হয়েছে। একবার পুনঃদরপত্র সাধারণ ঘটনা, প্রায়ই গ্রহণযোগ্য দরপত্র না পাওয়ার কারণে। বারবার ব্যর্থ দরপত্র পছন্দের দরদাতার জন্য অপেক্ষা বা কম উন্মুক্ত পদ্ধতিতে যাওয়ার উপায়ও হতে পারে।',
  rf_ra:'আবার কার্যাদেশ',rf_ra_why:'বার্ষিক ক্রয় পরিকল্পনার এই প্যাকেজের কার্যাদেশ আগেই দেওয়া হয়েছিল, তারপর কাজটির আবার কার্যাদেশ হয়েছে। প্রথম চুক্তি বাতিল হয়ে থাকতে পারে বা প্যাকেজ ভাগ হতে পারে, তবে একই কাজে দুইবার চুক্তিও হতে পারে। দুটি ই-জিপি পাতাই দেখুন।',
  rf_earlier:'আগের চেষ্টা',rf_later:'পরে আবার দরপত্র',rf_attempt:'{n} নম্বর চেষ্টা',
  rf_rtSum:'একাধিকবার দরপত্র হওয়া কাজ',rf_rtSub:'যেসব কাজের আগের দরপত্র চুক্তি ছাড়াই শেষ হয়েছে। ই-জিপির নিজস্ব পুনঃদরপত্র তথ্য থাকলে তা দিয়ে, না থাকলে অফিস, পরিকল্পনার প্যাকেজ ও শিরোনাম মিলিয়ে যুক্ত। একবার পুনঃদরপত্র সাধারণ; শুধু তৃতীয় বা পরের চেষ্টাকে সতর্ক সংকেত ধরা হয়েছে।',
  rf_rtStat:'{n} টি কাজে ({p}%) একাধিক দরপত্র লেগেছে; {k} টিতে তিন বা ততোধিক।',rf_rtRate:'সংস্থা অনুযায়ী আবার দরপত্র লাগার হার',
  rf_rtMost:'সবচেয়ে বেশি চেষ্টা',rf_raList:'আবার কার্যাদেশ হওয়া প্যাকেজ',
  rf_rtNote:'ই-জিপির তথ্য না থাকলে সংযোগ শিরোনাম থেকে করা, তাই মাঝে শিরোনাম বদলালে বাদ পড়তে পারে, আর প্রায় একই রকম দুটি কাজ ভুলে যুক্ত হতে পারে।'}
};
Object.assign(I18N.en,RSTR.en);Object.assign(I18N.bn,RSTR.bn);

/* the flag filter: '' (off), 'any', or one code */
state.flag='';
const hasFlag=w=>!state.flag||(w.fl&&(state.flag==='any'||w.fl.includes(state.flag)));
const rfWhy=(w,c)=>c==='dm'?tf('rf_dm_why',{p:num(100*(w.dms||0))}):c==='rt'?tf('rf_rt_why',{n:num(w.rtn||2)}):
  c==='lw'&&w.lw?tf('rf_lw_why',{k:num(w.lw[0]),e:num(w.lw[1],1),p:num(Math.max(1000,Math.floor(1/w.lw[2]/1000)*1000))}):t('rf_'+c+'_why');
/* data notes ("nt"): facts about the record, shown apart from the red flags */
function noteBox(w){
  const n=(w.nt||[]).filter(c=>NOTE_CODES.includes(c));
  return n.length?`<div class="rf rfi"><b>${t('nt_box')}</b>${n.map(c=>`<p><strong>${t('nt_'+c)}.</strong> ${esc(t('nt_'+c+'_why'))}</p>`).join('')}<small>${t('nt_boxNote')}</small></div>`:'';
}
/* links between attempts at the same work ("rp" earlier, "rn" later); buttons with data-id open the work */
function attemptLinks(ids,label){
  const it=(ids||[]).map(i=>BYID.get(i)).filter(Boolean);
  if(!it.length)return '';
  return `<p><strong>${label}:</strong></p>`+it.map(o=>`<button class="rfl" data-id="${esc(o.id)}">${dateFmt(o.pub)||'—'} · ${esc(o.raw||'')}${o.c?' · '+esc(o.c):''}${o.v?' · '+money(o.v):''}</button>`).join('');
}
function flagBox(w){
  const links=attemptLinks(w.rp,t('rf_earlier'))+attemptLinks(w.rn,t('rf_later'));
  if(!w.fl||!w.fl.length)return (links?`<div class="rf rfi">${links}</div>`:'')+noteBox(w);
  return `<div class="rf"><b>⚑ ${t('rf_box')}</b>${w.fl.map(c=>`<p><strong>${t('rf_'+c)}.</strong> ${esc(rfWhy(w,c))}</p>`).join('')}${links}<small>${t('rf_boxNote')} <a href="${REPORT_URL}" target="_blank" rel="noopener">${t('report')}</a></small></div>`+noteBox(w);
}
function flagChip(){
  const on=!!state.flag,lab=state.flag&&state.flag!=='any'?t('rf')+': '+t('rf_'+state.flag)+' ✕':t('rf');
  return `<button class="chip tool rfchip" id="rfopen" aria-pressed="${on}">⚑ ${lab}</button>`;
}

/* plan packages never tendered, loaded when first needed */
let IDLE=null,idleLoading=false;
function loadIdle(){if(IDLE||idleLoading)return;idleLoading=true;
  fetch(DDIR+'flags.json'+VQ).then(r=>r.json()).then(d=>{IDLE=d.idle_plans||[];if($('insights').classList.contains('open')){const y=$('ibody').scrollTop;renderInsights();$('ibody').scrollTop=y}}).catch(()=>{IDLE=[]})}

function redFlagCards(L){
  // the summary counts ignore the flag filter itself, so the rows still show every flag type
  const base=state.flag?compute(true):L;
  const fl=base.filter(w=>w.fl),two=fl.filter(w=>w.fl.length>=2).sort((a,b)=>b.fl.length-a.fl.length||(b.v||0)-(a.v||0));
  const rows=[{key:'any',n:fl.length,v:fl.reduce((a,w)=>a+(w.v||0),0)},...RF_CODES.map(c=>{const it=base.filter(w=>w.fl&&w.fl.includes(c));return {key:c,n:it.length,v:it.reduce((a,w)=>a+(w.v||0),0)}})];
  const flv=rows[0].v;
  const rowHtml=rows.map(g=>`<button class="brow" data-act="rflag" data-key="${g.key}" aria-pressed="${state.flag===g.key}"><span class="nm">${g.key==='any'?t('rf_any'):t('rf_'+g.key)}</span>
    <span class="track" data-tip="${esc(g.key==='any'?t('rf_any'):t('rf_'+g.key))}: ${num(g.n)} ${t('works')} · ${money(g.v)||'—'}"><i style="width:${Math.max(.5,100*g.n/Math.max(1,base.length))}%;background:#c0392b;border-radius:0 4px 4px 0"></i></span>
    <span class="vl">${num(g.n)}<small>${money(g.v)||'—'}</small></span></button>`).join('');
  // price at a fixed share of the plan estimate
  const pr=base.filter(w=>w.v&&w.es&&!w.na).map(w=>(w._r=w.v/w.es,w)),at=x=>w=>Math.abs(w._r-x)<=5e-4;
  const g95=pr.filter(at(.95)),g90=pr.filter(at(.90)),g100=pr.filter(at(1)),fixed=g95.length+g90.length+g100.length;
  const bidsMed=a=>{const b=a.filter(w=>w.br).map(w=>w.br);return b.length?tf('rf_medBids',{n:num(median(b))}):''};
  const pg=[{key:t('rf_at95'),it:g95},{key:t('rf_at90'),it:g90},{key:t('rf_at100'),it:g100},{key:t('rf_other'),it:pr.filter(w=>!at(.95)(w)&&!at(.90)(w)&&!at(1)(w))}]
    .map(g=>({key:g.key,n:g.it.length,v:g.it.reduce((a,w)=>a+w.v,0),meth:groupBy(g.it,w=>w.m||'—').sort((a,b)=>b.n-a.n).slice(0,2).map(m=>m.key+' '+num(m.n)).join(', '),bids:bidsMed(g.it)}));
  const pmax=Math.max(1,...pg.map(g=>g.n));
  const priceRows=pg.map(g=>`<div class="brow"><span class="nm">${esc(g.key)}<small>${esc(g.meth)}</small></span><span class="track" data-tip="${esc(g.key)}: ${num(g.n)} ${t('i_contracts')} · ${money(g.v)}"><i style="width:${Math.max(.5,100*g.n/pmax)}%;border-radius:0 4px 4px 0"></i></span><span class="vl">${num(g.n)}<small>${esc(g.bids)}</small></span></div>`).join('');
  const full1=g100.filter(w=>w.br===1).length;
  // plans never tendered, filtered by agency and year range
  loadIdle();
  const idle=IDLE?IDLE.filter(p=>(!state.dist||!p.d||p.d===state.dist)&&(!state.agency.size||state.agency.has(p.a))&&(()=>{const y=+p.fy.slice(0,4)+1;return y>=state.y0&&y<=state.y1})()):null;
  const idleHtml=!idle?`<p class="sub">${t('rf_loading')}</p>`:!idle.length?`<div class="sub">${t('i_none')}</div>`:
    `<p class="stat">${tf('rf_idleStat',{n:`<b>${num(idle.length)}</b>`,v:money(idle.reduce((a,p)=>a+(p.es||0),0))})}</p>
     ${barRows(groupBy(idle.map(p=>({...p,v:p.es})),p=>p.a).sort((a,b)=>b.v-a.v),{label:g=>t('a_'+g.key).split(' (')[0],unit:t('rf_pkgs')})}
     ${idle.slice(0,6).map(p=>`<div class="flag"><b>${esc(p.t)}</b><span>${esc(p.fy)} · ${esc(p.o)} · ${money(p.es)} · ${esc(p.m)} · ${esc(p.pk)}</span></div>`).join('')}
     ${idle.length>6?`<div class="sub" style="margin-top:6px">${tf('i_more',{n:num(idle.length-6)})}</div>`:''}`;
  const meta=w=>`${esc(w.u||t('district'))}${w.c?' · '+esc(w.c):''}${w.v?' · '+money(w.v):''}`;
  // works tendered more than once: attempts are linked in build_flags.py; the rate counts every work that reached a tender
  const rt=base.filter(w=>(w.rtn||0)>=2),rt3=rt.filter(w=>w.rtn>=3),rtf=base.filter(w=>w.fl&&w.fl.includes('rt')),ra=base.filter(w=>w.fl&&w.fl.includes('ra'));
  const rate=groupBy(base,w=>w.a).filter(g=>g.n>=30).map(g=>{const r=g.items.filter(w=>(w.rtn||0)>=2).length;return {...g,r,p:r/g.n}}).sort((a,b)=>b.p-a.p);
  const pmaxR=Math.max(.01,...rate.map(g=>g.p));
  const rateRows=rate.map(g=>{const lab=t('a_'+g.key).split(' (')[0];return `<div class="brow"><span class="nm" title="${esc(lab)}">${esc(lab)}<small>${num(g.n)} ${t('works')}</small></span><span class="track" data-tip="${esc(lab)}: ${num(g.r)} / ${num(g.n)}"><i style="width:${Math.max(.5,100*g.p/pmaxR)}%;background:#c0392b;border-radius:0 4px 4px 0"></i></span><span class="vl">${num(100*g.p,1)}%<small>${num(g.r)}</small></span></div>`}).join('');
  const most=[...rt3].sort((a,b)=>b.rtn-a.rtn||(b.v||0)-(a.v||0));
  const rtCard=`<div class="card"><h3>${t('rf_rtSum')}</h3><p class="sub">${t('rf_rtSub')}</p>
    <p class="stat">${rt.length?tf('rf_rtStat',{n:`<b>${num(rt.length)}</b>`,p:num(100*rt.length/(base.length||1),1),k:num(rt3.length)}):t('i_none')}</p>
    ${rt.length?`<button class="brow" data-act="rflag" data-key="rt" aria-pressed="${state.flag==='rt'}"><span class="nm">${t('rf_rt')}</span><span class="track"><i style="width:${Math.max(.5,100*rtf.length/rt.length)}%;background:#c0392b;border-radius:0 4px 4px 0"></i></span><span class="vl">${num(rtf.length)}<small>${money(rtf.reduce((a,w)=>a+(w.v||0),0))||'—'}</small></span></button>
    <h3 style="font-size:14px;margin-top:12px">${t('rf_rtRate')}</h3>${rateRows}
    <h3 style="font-size:14px;margin-top:12px">${t('rf_rtMost')}</h3>${flagRows(most,w=>`<em>${tf('rf_attempt',{n:num(w.rtn||2)})}</em> · ${meta(w)}`,5)}`:''}
    ${ra.length?`<h3 style="font-size:14px;margin-top:12px">${t('rf_raList')} (${num(ra.length)})</h3>${flagRows(ra,w=>`<em>${t('rf_ra')}</em> · ${meta(w)}`,5)}`:''}
    <div class="caveat">${t('rf_rtNote')}</div></div>`;
  return `<div class="card wide rfcard"><h3>⚑ ${t('rf_sum')}</h3><p class="sub">${t('rf_sumSub')}</p>
    <p class="stat">${tf('rf_sumStat',{n:`<b>${num(fl.length)}</b>`,m:num(base.length),p:num(100*fl.length/(base.length||1)),v:money(flv)||'—',k:num(two.length)})}</p>${rowHtml}
    <h3 style="font-size:14px;margin-top:14px">${t('rf_two')} (${num(two.length)})</h3>
    ${flagRows(two,w=>`<em>${w.fl.map(c=>t('rf_'+c)).join(' · ')}</em> · ${meta(w)}`,6)}</div>
   <div class="card"><h3>${t('rf_price')}</h3><p class="sub">${t('rf_priceSub')}</p>
    <p class="stat">${pr.length?tf('rf_priceStat',{p:`<b>${num(100*fixed/pr.length)}</b>`}):t('i_none')}</p>${pr.length?priceRows:''}
    <div class="caveat">${tf('rf_priceNote',{n:num(full1)})}</div></div>
   <div class="card"><h3>${t('rf_idle')}</h3><p class="sub">${t('rf_idleSub')}</p>${idleHtml}<div class="caveat">${t('rf_idleNote')}</div></div>${rtCard}`;
}
