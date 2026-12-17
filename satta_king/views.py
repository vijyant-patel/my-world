from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import DailyNumber
from .services import predict_heuristic, predict_ml, get_tens, get_ones
import json

@login_required
def dashboard(request):
    default_categories = ['DSWR', 'DLBZ', 'SRGN', 'FRBD', 'GZBD', 'GALI']
    
    order_param = request.GET.get('order')
    if order_param:
        categories = order_param.split(',')
        # Fallback for missing ones
        categories += [c for c in default_categories if c not in categories]
    else:
        categories = default_categories
    
    
    timings = {
        'DSWR': {'moti': '1.30', 'last': '4.00'},
        'DLBZ': {'moti': '2.10', 'last': '3.00'},
        'SRGN': {'moti': '3.50', 'last': '4.30'},
        'FRBD': {'moti': '5.00', 'last': '5.50'},
        'GZBD': {'moti': '8.00', 'last': '9.30'},
        'GALI': {'moti': '10.15', 'last': '11.30'},
    }
    
    # Defaults
    predict_count = int(request.GET.get('predict_count', 53))
    tens_ones_count = int(request.GET.get('tens_ones_count', 5))
    validation_rows = int(request.GET.get('validation_rows', 10))
    model_type = request.GET.get('model_type', 'HEURISTIC')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_number':
            index_str = request.POST.get('index_num')
            category = request.POST.get('category')
            number_str = request.POST.get('number')
            
            if index_str and category and number_str:
                DailyNumber.objects.update_or_create(
                    index_num=int(index_str),
                    category=category,
                    defaults={'number': int(number_str)}
                )
        return redirect('satta_dashboard')

    # Group records by index to build the list properly (aligned by index_num)
    all_indices = list(DailyNumber.objects.values_list('index_num', flat=True).distinct().order_by('index_num'))
    data_by_cat = {cat: [] for cat in categories}
    
    for idx in all_indices:
        records = DailyNumber.objects.filter(index_num=idx)
        cat_map = {r.category: r.number for r in records}
        for cat in categories:
            if cat in cat_map:
                data_by_cat[cat].append(cat_map[cat])
            else:
                data_by_cat[cat].append(None) # Pad missing with None

    max_len = len(all_indices)
    test_start = max(0, max_len - validation_rows)

    run_prediction = request.GET.get('run_prediction') == 'true'
    validation_data = []
    predictions = {}
    
    if run_prediction:
        for i in range(test_start, max_len):
            real_index = all_indices[i]
            row = {'index': real_index, 'actuals': {}, 'num_oks': {}, 'ten_oks': {}, 'one_oks': {}, 'preds': {}}
            for cat in categories:
                actual = data_by_cat[cat][i]
                
                # History is all non-None values before index i
                history = [x for x in data_by_cat[cat][:i] if x is not None]
                
                if actual is not None and len(history) > 10:
                    if model_type == 'ML':
                        preds_num = predict_ml(history, count=predict_count)
                        preds_ten = predict_ml([get_tens(x) for x in history], count=tens_ones_count, is_digit=True)
                        preds_one = predict_ml([get_ones(x) for x in history], count=tens_ones_count, is_digit=True)
                    else:
                        from .services import predict_heuristic, predict_heuristic_digits
                        preds_num = predict_heuristic(history, count=predict_count)
                        preds_ten = predict_heuristic_digits([get_tens(x) for x in history], count=tens_ones_count)
                        preds_one = predict_heuristic_digits([get_ones(x) for x in history], count=tens_ones_count)

                    row['actuals'][cat] = f"{actual:02d}"
                    row['num_oks'][cat] = "✔" if actual in preds_num else "✘"
                    row['ten_oks'][cat] = "✔" if get_tens(actual) in preds_ten else "✘"
                    row['one_oks'][cat] = "✔" if get_ones(actual) in preds_one else "✘"
                    row['preds'][cat] = [f"{x:02d}" for x in sorted(preds_num)]
                else:
                    row['actuals'][cat] = actual if actual is not None else "-"
                    row['num_oks'][cat] = "-"
                    row['ten_oks'][cat] = "-"
                    row['one_oks'][cat] = "-"
                    row['preds'][cat] = []
            
            # Add JSON version of preds for the popup
            row['preds_json'] = json.dumps(row['preds'])
            validation_data.append(row)
            
        # Generate Future Predictions
        for cat in categories:
            records = [x for x in data_by_cat[cat] if x is not None]
            if len(records) > 10:
                if model_type == 'ML':
                    p_num = predict_ml(records, count=predict_count)
                    p_ten = predict_ml([get_tens(x) for x in records], count=tens_ones_count, is_digit=True)
                    p_one = predict_ml([get_ones(x) for x in records], count=tens_ones_count, is_digit=True)
                else:
                    from .services import predict_heuristic, predict_heuristic_digits
                    p_num = predict_heuristic(records, count=predict_count)
                    p_ten = predict_heuristic_digits([get_tens(x) for x in records], count=tens_ones_count)
                    p_one = predict_heuristic_digits([get_ones(x) for x in records], count=tens_ones_count)
                rem_num = [x for x in range(100) if x not in p_num]
                predictions[cat] = {
                    'num': [f"{x:02d}" for x in sorted(p_num)],
                    'rem': [f"{x:02d}" for x in sorted(rem_num)],
                    'ten': sorted(p_ten),
                    'one': sorted(p_one),
                    'moti': timings[cat]['moti'],
                    'last': timings[cat]['last']
                }
            else:
                predictions[cat] = None
                
    next_index = max(all_indices) + 1 if all_indices else 0

    win_rates = {}
    for cat in categories:
        total = 0
        wins = 0
        for row in validation_data:
            if cat in row['num_oks'] and row['num_oks'][cat] not in ["-", ""]:
                total += 1
                if row['num_oks'][cat] == "✔":
                    wins += 1
        win_rates[cat] = round((wins / total) * 100, 1) if total > 0 else 0

    context = {
        'categories': categories,
        'validation_data': validation_data,
        'predictions': predictions,
        'next_index': next_index,
        'timings': timings,
        'predict_count': predict_count,
        'tens_ones_count': tens_ones_count,
        'validation_rows': validation_rows,
        'model_type': model_type,
        'win_rates': win_rates
    }
    return render(request, 'satta_king/dashboard.html', context)


from collections import Counter
from django.http import JsonResponse

@login_required
def api_magic_numbers(request):
    categories = ['DSWR', 'DLBZ', 'SRGN', 'FRBD', 'GZBD', 'GALI']
    all_records = DailyNumber.objects.all().order_by('index_num')
    raw_by_idx = {}
    for r in all_records:
        if r.index_num not in raw_by_idx:
            raw_by_idx[r.index_num] = {}
        raw_by_idx[r.index_num][r.category] = r.number

    all_indices = sorted(raw_by_idx.keys())
    data_by_index = {}
    data_with_cats = {}
    sequence = []
    for idx in all_indices:
        cat_map = raw_by_idx[idx]
        row_nums = []
        cat_pairs = []
        for cat in categories:
            if cat in cat_map and cat_map[cat] is not None:
                val = cat_map[cat]
                row_nums.append(val)
                sequence.append(val)
                cat_pairs.append((cat, val))
        data_by_index[idx] = row_nums
        data_with_cats[idx] = cat_pairs

    valid_indices = [idx for idx in all_indices if len(data_by_index[idx]) > 0]
    target_count = int(request.GET.get('count', 47))
    target_count = max(1, min(99, target_count))
    mode = request.GET.get('mode', 'hit') # 'hit', 'avoid', 'solver', 'audit', 'fusion', or 'tens_ones'
    target_steps = int(request.GET.get('steps', 4))
    target_steps = max(2, min(10, target_steps))

    total_freq = {}
    for x in sequence:
        total_freq[x] = total_freq.get(x, 0) + 1

    def solve_step_minimal(seq, max_steps, prev_set=None):
        max_misses = max_steps - 1
        selected = set()
        for _ in range(99):
            hit_indices = [-1] + [i for i, x in enumerate(seq) if x in selected] + [len(seq)]
            max_seen = 0
            violating_segments = []
            for s_idx in range(len(hit_indices) - 1):
                streak_len = hit_indices[s_idx + 1] - hit_indices[s_idx] - 1
                if streak_len > max_seen:
                    max_seen = streak_len
                if streak_len > max_misses:
                    violating_segments.append((hit_indices[s_idx] + 1, hit_indices[s_idx + 1]))
            if max_seen <= max_misses or not violating_segments:
                break
            candidate_counts = {}
            for start, end in violating_segments:
                for i in range(start, end):
                    val = seq[i]
                    if val not in selected:
                        candidate_counts[val] = candidate_counts.get(val, 0) + 1
            if not candidate_counts:
                break
            # Tareeqa 2: Prioritize violating gaps, then anchor to prev_set, then total historical frequency
            best_n = max(candidate_counts, key=lambda n: (
                candidate_counts[n],
                1 if (prev_set and n in prev_set) else 0,
                total_freq.get(n, 0)
            ))
            selected.add(best_n)
        return selected

    def get_magic_set_fast(training_rows, k):
        if not training_rows or k <= 0:
            return set()
        num_to_rows = {n: [i for i, r in enumerate(training_rows) if n in r] for n in range(100)}
        row_lens = [len(r) for r in training_rows]
        selected = set()
        current_hits = [0] * len(training_rows)
        for _ in range(k):
            best_n = -1
            best_delta = 0
            for n in range(100):
                if n in selected:
                    continue
                delta = 0
                for i in num_to_rows[n]:
                    h = current_hits[i]
                    m = row_lens[i] - h
                    before = 1000 + m * m if h == 0 else (50 + m * m if h == 1 else m * m)
                    h_new = h + 1
                    m_new = m - 1
                    after = 50 + m_new * m_new if h_new == 1 else m_new * m_new
                    delta += (after - before)
                if delta < best_delta:
                    best_delta = delta
                    best_n = n
            if best_n == -1:
                remaining = [n for n in range(100) if n not in selected]
                if remaining:
                    best_n = remaining[0]
                else:
                    break
            selected.add(best_n)
            for i in num_to_rows[best_n]:
                current_hits[i] += 1
        return selected

    def predict_for_rows(history_rows):
        if mode == 'avoid':
            # To get K numbers that should NOT come,
            # we isolate the top (100 - K) numbers that have a chance to come,
            # and take the remaining K numbers as the safest drop/avoid numbers.
            top_k = max(1, min(99, 100 - target_count))
            top_set = get_magic_set_fast(history_rows, top_k)
            return set(range(100)) - top_set
        elif mode == 'solver':
            hist_seq = []
            for r in history_rows:
                hist_seq.extend(r)
            return solve_step_minimal(hist_seq, target_steps)
        else:
            return get_magic_set_fast(history_rows, target_count)

    def evaluate_day_fresh_start(day_games, day_model, max_steps, step_distribution):
        """Evaluate one day independently from Step 1 (no carryover from previous day)."""
        running_streak = 0
        day_matches = []
        day_fails = 0
        cat_results = {}

        for cat, val in day_games:
            is_hit = (val in day_model)
            if is_hit:
                step_won = running_streak + 1
                if step_won <= max_steps:
                    step_distribution[step_won] += 1
                else:
                    step_distribution['fail'] += 1
                    day_fails += 1
                cat_results[cat] = {'val': f'{val:02d}', 'hit': True, 'step': step_won}
                running_streak = 0
                day_matches.append(f'{val:02d}')
            else:
                running_streak += 1
                if running_streak >= max_steps:
                    day_fails += 1
                cat_results[cat] = {'val': f'{val:02d}', 'hit': False, 'step': running_streak}

        # Count unclosed end-of-day fail streak (including 0/6 days) once in step_distribution
        if running_streak >= max_steps:
            step_distribution['fail'] += 1

        return day_matches, day_fails, cat_results

    if mode == 'audit':
        # True Day-Wise Walk-Forward Audit (Per-Day Fresh Start from Step 1):
        # Every day pos >= min_history (10) uses ONLY data strictly before that day pos.
        # Streak resets to 0 at the start of every day (DSWR = Step 1).
        min_history = 10
        step_distribution = {i: 0 for i in range(1, target_steps + 1)}
        step_distribution['fail'] = 0
        day_audits = {}
        daily_changes = []
        prev_day_model = None

        for pos, current_idx in enumerate(valid_indices):
            if pos < min_history:
                continue
            past_seq = []
            for i in valid_indices[:pos]:
                past_seq.extend(data_by_index[i])
            day_model = solve_step_minimal(past_seq, target_steps, prev_set=prev_day_model)

            if prev_day_model is not None:
                added_nums = sorted(list(day_model - prev_day_model))
                removed_nums = sorted(list(prev_day_model - day_model))
                stable_count = len(day_model & prev_day_model)
            else:
                added_nums = []
                removed_nums = []
                stable_count = len(day_model)

            day_games = data_with_cats.get(current_idx, [])
            day_matches, day_fails, cat_results = evaluate_day_fresh_start(
                day_games, day_model, target_steps, step_distribution
            )

            change_info = {
                'day': str(current_idx),
                'changed_count': len(added_nums),
                'stable_count': stable_count,
                'total_count': len(day_model),
                'added': [f'{x:02d}' for x in added_nums],
                'removed': [f'{x:02d}' for x in removed_nums],
                'has_fail': (day_fails > 0 or len(day_matches) == 0)
            }
            daily_changes.append(change_info)

            day_audits[str(current_idx)] = {
                'model_size': len(day_model),
                'preds': [f'{x:02d}' for x in sorted(list(day_model))],
                'hits': len(day_matches),
                'matched': day_matches,
                'total': len(day_games),
                'has_fail': (day_fails > 0 or len(day_matches) == 0),
                'fail_count': day_fails,
                'cat_results': cat_results,
                'changes': change_info
            }
            prev_day_model = day_model

        # Future numbers for upcoming next game using 100% available data
        future_set = solve_step_minimal(sequence, target_steps, prev_set=prev_day_model)

        if prev_day_model is not None:
            up_added = sorted(list(future_set - prev_day_model))
            up_removed = sorted(list(prev_day_model - future_set))
            up_stable = len(future_set & prev_day_model)
        else:
            up_added = []
            up_removed = []
            up_stable = len(future_set)

        upcoming_changes = {
            'changed_count': len(up_added),
            'stable_count': up_stable,
            'total_count': len(future_set),
            'added': [f'{x:02d}' for x in up_added],
            'removed': [f'{x:02d}' for x in up_removed]
        }

        pass_days = sum(1 for d in day_audits.values() if not d['has_fail'])
        fail_days = sum(1 for d in day_audits.values() if d['has_fail'])

        return JsonResponse({
            'mode': 'audit',
            'target_steps': target_steps,
            'numbers': sorted(list(future_set)),
            'never_appeared': sorted([n for n in future_set if n not in sequence]),
            'day_audits': day_audits,
            'daily_changes': daily_changes[::-1],
            'upcoming_changes': upcoming_changes,
            'step_distribution': step_distribution,
            'history_length': len(sequence),
            'audit_summary': {
                'total_days': len(day_audits),
                'pass_days': pass_days,
                'fail_days': fail_days,
                'pass_rate': round((pass_days / len(day_audits) * 100) if day_audits else 0, 1),
                'fail_rate': round((fail_days / len(day_audits) * 100) if day_audits else 0, 1),
            }
        })

    if mode == 'fusion':
        fusion_count = int(request.GET.get('count', 47))
        fusion_count = max(30, min(65, fusion_count))
        fusion_steps = target_steps

        def build_fusion_model(past_sequence, past_row_list, k, max_s, prev_set=None):
            top_60 = get_magic_set_fast(past_row_list, 60)
            avoid = set(range(100)) - top_60
            # Keep at least 4-step gap shield when max_s >= 4 so raising Max Steps never weakens the 47-number set
            solver_s = solve_step_minimal(past_sequence, min(max_s, 4), prev_set=prev_set)
            magic_s = get_magic_set_fast(past_row_list, k)
            candidates = (solver_s | magic_s) - avoid
            f_map = {}
            for x in past_sequence:
                f_map[x] = f_map.get(x, 0) + 1
            for x in past_sequence[-60:]:
                f_map[x] = f_map.get(x, 0) + 1
            # Tareeqa 2: Anchor to prev_set to prevent unnecessary shifting
            ranked = sorted(list(candidates), key=lambda x: (
                1 if (prev_set and x in prev_set) else 0,
                f_map.get(x, 0)
            ), reverse=True)
            if len(ranked) < k:
                rem = [n for n in range(100) if n not in ranked and n not in avoid]
                rem.sort(key=lambda x: (1 if (prev_set and x in prev_set) else 0, f_map.get(x, 0)), reverse=True)
                ranked.extend(rem[:k - len(ranked)])
            return set(ranked[:k])

        min_history = 10
        step_distribution = {i: 0 for i in range(1, fusion_steps + 1)}
        step_distribution['fail'] = 0
        day_audits = {}
        daily_changes = []
        prev_day_model = None

        for pos, current_idx in enumerate(valid_indices):
            if pos < min_history:
                continue
            past_indices = valid_indices[:pos]
            past_seq = []
            for i in past_indices:
                past_seq.extend(data_by_index[i])
            past_rows = [data_by_index[i] for i in past_indices]

            day_model = build_fusion_model(past_seq, past_rows, fusion_count, fusion_steps, prev_set=prev_day_model)

            if prev_day_model is not None:
                added_nums = sorted(list(day_model - prev_day_model))
                removed_nums = sorted(list(prev_day_model - day_model))
                stable_count = len(day_model & prev_day_model)
            else:
                added_nums = []
                removed_nums = []
                stable_count = len(day_model)

            day_games = data_with_cats.get(current_idx, [])
            day_matches, day_fails, cat_results = evaluate_day_fresh_start(
                day_games, day_model, fusion_steps, step_distribution
            )

            change_info = {
                'day': str(current_idx),
                'changed_count': len(added_nums),
                'stable_count': stable_count,
                'total_count': len(day_model),
                'added': [f'{x:02d}' for x in added_nums],
                'removed': [f'{x:02d}' for x in removed_nums],
                'has_fail': (day_fails > 0 or len(day_matches) == 0)
            }
            daily_changes.append(change_info)

            day_audits[str(current_idx)] = {
                'model_size': len(day_model),
                'preds': [f'{x:02d}' for x in sorted(list(day_model))],
                'hits': len(day_matches),
                'matched': day_matches,
                'total': len(day_games),
                'has_fail': (day_fails > 0 or len(day_matches) == 0),
                'fail_count': day_fails,
                'cat_results': cat_results,
                'changes': change_info
            }
            prev_day_model = day_model

        all_rows = [data_by_index[i] for i in valid_indices]
        future_set = build_fusion_model(sequence, all_rows, fusion_count, fusion_steps, prev_set=prev_day_model)

        if prev_day_model is not None:
            up_added = sorted(list(future_set - prev_day_model))
            up_removed = sorted(list(prev_day_model - future_set))
            up_stable = len(future_set & prev_day_model)
        else:
            up_added = []
            up_removed = []
            up_stable = len(future_set)

        upcoming_changes = {
            'changed_count': len(up_added),
            'stable_count': up_stable,
            'total_count': len(future_set),
            'added': [f'{x:02d}' for x in up_added],
            'removed': [f'{x:02d}' for x in up_removed]
        }

        pass_days = sum(1 for d in day_audits.values() if not d['has_fail'])
        fail_days = sum(1 for d in day_audits.values() if d['has_fail'])
        tot_days = len(day_audits)
        tot_wins = sum(step_distribution[s] for s in range(1, fusion_steps + 1))
        tot_seqs = tot_wins + step_distribution['fail']
        accuracy_pct = round((tot_wins / tot_seqs * 100) if tot_seqs else 0, 1)

        return JsonResponse({
            'mode': 'fusion',
            'target_steps': fusion_steps,
            'target_count': fusion_count,
            'accuracy': accuracy_pct,
            'numbers': sorted(list(future_set)),
            'never_appeared': sorted([n for n in future_set if n not in sequence]),
            'day_audits': day_audits,
            'daily_changes': daily_changes[::-1],
            'upcoming_changes': upcoming_changes,
            'step_distribution': step_distribution,
            'history_length': len(sequence),
            'audit_summary': {
                'total_days': tot_days,
                'pass_days': pass_days,
                'fail_days': fail_days,
                'pass_rate': round((pass_days / tot_days * 100) if tot_days else 0, 1),
                'fail_rate': round((fail_days / tot_days * 100) if tot_days else 0, 1),
                'seq_accuracy': accuracy_pct,
                'total_wins': tot_wins,
                'total_fails': step_distribution['fail']
            }
        })

    if mode == 'tens_ones':
        to_count = max(1, min(99, target_count))
        min_history = 30

        def build_tens_ones_set(g_seq, m_seq, k):
            tg = Counter(x // 10 for x in g_seq[-90:])
            og = Counter(x % 10 for x in g_seq[-90:])
            tm = Counter(x // 10 for x in m_seq[-30:])
            om = Counter(x % 10 for x in m_seq[-30:])
            scores = []
            for n in range(100):
                t, o = n // 10, n % 10
                st = (tg[t] + 1) * (tm[t] + 1)
                so = (og[o] + 1) * (om[o] + 1)
                scores.append((st * so, n))
            scores.sort(reverse=True)
            return {n for _, n in scores[:k]}

        def last_k_distinct_digits(seq_digits, k):
            out = []
            for d in reversed(seq_digits):
                if d not in out:
                    out.append(d)
                if len(out) == k:
                    break
            for d in range(10):
                if len(out) == k:
                    break
                if d not in out:
                    out.append(d)
            return out

        g_hist = []
        ones_seq = []
        c_hist = {c: [] for c in categories}
        day_audits = {}
        daily_changes = []
        ones_history = []
        first_win_dist = {i: 0 for i in range(1, 7)}
        first_win_dist['zero_day'] = 0
        ones_first_win_dist = {i: 0 for i in range(1, 7)}
        ones_first_win_dist['zero_day'] = 0
        seq_step_dist = {i: 0 for i in range(1, target_steps + 1)}
        seq_step_dist['fail'] = 0

        prev_dswr_set = None
        cont_miss = 0
        max_cont_miss = 0
        ones_cont_miss = 0
        ones_max_cont_miss = 0
        ones_total_hits = 0
        total_draws = 0
        total_hits = 0
        completed_days = 0
        latest_idx = valid_indices[-1] if valid_indices else None
        latest_incomplete = (latest_idx is not None and len(data_with_cats[latest_idx]) < len(categories))

        for pos, current_idx in enumerate(valid_indices):
            day_games = data_with_cats.get(current_idx, [])
            is_incomplete_today = (latest_incomplete and current_idx == latest_idx)

            if pos < min_history:
                for cat, val in day_games:
                    g_hist.append(val)
                    ones_seq.append(val % 10)
                    c_hist[cat].append(val)
                continue

            day_matches = []
            cat_results = {}
            ones_cat_results = {}
            first_win_step = None
            ones_first_win_step = None
            ones_running_streak = 0
            ones_day_hits = 0
            running_streak = 0
            day_fails = 0
            first_market_set = None

            for step_idx, (cat, val) in enumerate(day_games, start=1):
                m_set = build_tens_ones_set(g_hist, c_hist[cat], to_count)
                if first_market_set is None:
                    first_market_set = m_set

                # Avoid Last 5 Unique Ones digits (computed strictly before this draw)
                recent_5_ones = set(last_k_distinct_digits(ones_seq, 5))
                given_ones = sorted([d for d in range(10) if d not in recent_5_ones])
                actual_one = val % 10
                is_one_hit = (actual_one in given_ones)

                if is_one_hit:
                    if not is_incomplete_today:
                        ones_total_hits += 1
                    ones_day_hits += 1
                    one_step_won = ones_running_streak + 1
                    if ones_first_win_step is None:
                        ones_first_win_step = step_idx
                    ones_cat_results[cat] = {
                        'val': f'{val:02d}',
                        'one': actual_one,
                        'given': given_ones,
                        'hit': True,
                        'step': one_step_won,
                    }
                    ones_running_streak = 0
                    ones_cont_miss = 0
                else:
                    ones_running_streak += 1
                    ones_cont_miss += 1
                    if not is_incomplete_today and ones_cont_miss > ones_max_cont_miss:
                        ones_max_cont_miss = ones_cont_miss
                    ones_cat_results[cat] = {
                        'val': f'{val:02d}',
                        'one': actual_one,
                        'given': given_ones,
                        'hit': False,
                        'step': ones_running_streak,
                    }

                is_hit = (val in m_set)
                if not is_incomplete_today:
                    total_draws += 1

                if is_hit:
                    if not is_incomplete_today:
                        total_hits += 1
                    step_won = running_streak + 1
                    if first_win_step is None:
                        first_win_step = step_idx
                    if not is_incomplete_today:
                        if step_won <= target_steps:
                            seq_step_dist[step_won] += 1
                        else:
                            seq_step_dist['fail'] += 1
                            day_fails += 1
                    cat_results[cat] = {'val': f'{val:02d}', 'hit': True, 'step': step_won}
                    day_matches.append(f'{val:02d}')
                    running_streak = 0
                    cont_miss = 0
                else:
                    running_streak += 1
                    cont_miss += 1
                    if not is_incomplete_today:
                        if running_streak >= target_steps:
                            day_fails += 1
                        if cont_miss > max_cont_miss:
                            max_cont_miss = cont_miss
                    cat_results[cat] = {'val': f'{val:02d}', 'hit': False, 'step': running_streak}

                # Strictly update history AFTER predicting & scoring
                g_hist.append(val)
                ones_seq.append(actual_one)
                c_hist[cat].append(val)

            if not is_incomplete_today:
                completed_days += 1
                if first_win_step is not None:
                    first_win_dist[first_win_step] += 1
                else:
                    first_win_dist['zero_day'] += 1
                if ones_first_win_step is not None:
                    ones_first_win_dist[ones_first_win_step] += 1
                else:
                    ones_first_win_dist['zero_day'] += 1
                if running_streak >= target_steps:
                    seq_step_dist['fail'] += 1

            if first_market_set is not None and prev_dswr_set is not None:
                added_nums = sorted(list(first_market_set - prev_dswr_set))
                removed_nums = sorted(list(prev_dswr_set - first_market_set))
                stable_count = len(first_market_set & prev_dswr_set)
            elif first_market_set is not None:
                added_nums = []
                removed_nums = []
                stable_count = len(first_market_set)
            else:
                added_nums, removed_nums, stable_count = [], [], 0

            has_day_fail = False if is_incomplete_today else (len(day_matches) == 0 or (first_win_step is not None and first_win_step > target_steps))
            ones_has_fail = False if is_incomplete_today else (ones_day_hits == 0)
            change_info = {
                'day': str(current_idx),
                'changed_count': len(added_nums),
                'stable_count': stable_count,
                'total_count': len(first_market_set) if first_market_set else to_count,
                'added': [f'{x:02d}' for x in added_nums],
                'removed': [f'{x:02d}' for x in removed_nums],
                'has_fail': has_day_fail,
                'is_incomplete': is_incomplete_today,
            }
            daily_changes.append(change_info)

            ones_history.append({
                'day': str(current_idx),
                'first_win_step': ones_first_win_step,
                'hits': ones_day_hits,
                'total': len(day_games),
                'has_fail': ones_has_fail,
                'is_incomplete': is_incomplete_today,
                'markets': ones_cat_results,
            })

            day_audits[str(current_idx)] = {
                'model_size': to_count,
                'preds': [f'{x:02d}' for x in sorted(list(first_market_set))] if first_market_set else [],
                'hits': len(day_matches),
                'matched': day_matches,
                'total': len(day_games),
                'has_fail': has_day_fail,
                'is_incomplete': is_incomplete_today,
                'first_win_step': first_win_step,
                'fail_count': day_fails,
                'cat_results': cat_results,
                'ones_hits': ones_day_hits,
                'ones_first_win_step': ones_first_win_step,
                'ones_has_fail': ones_has_fail,
                'ones_cat_results': ones_cat_results,
                'changes': change_info,
            }
            if first_market_set is not None:
                prev_dswr_set = first_market_set

        # Upcoming predictions for all 6 markets using 100% available history up to now
        latest_cat_map = raw_by_idx.get(latest_idx, {}) if latest_incomplete else {}
        upcoming_by_market = {}
        next_market_cat = None
        for cat in categories:
            m_set = build_tens_ones_set(g_hist, c_hist[cat], to_count)
            done_val = latest_cat_map.get(cat) if latest_incomplete else None
            if done_val is not None:
                # Recompute using the set that existed BEFORE done_val (already in day_audits!)
                aud = day_audits.get(str(latest_idx), {}).get('cat_results', {}).get(cat)
                upcoming_by_market[cat] = {
                    'status': 'DONE',
                    'actual': f'{done_val:02d}',
                    'hit': aud['hit'] if aud else False,
                    'numbers': [f'{n:02d}' for n in sorted(m_set)],
                }
            else:
                is_next = (next_market_cat is None)
                if is_next:
                    next_market_cat = cat
                upcoming_by_market[cat] = {
                    'status': 'NEXT' if is_next else 'PENDING',
                    'numbers': [f'{n:02d}' for n in sorted(m_set)],
                }

        if next_market_cat is None:
            next_market_cat = categories[0]
        primary_future_set = build_tens_ones_set(g_hist, c_hist[next_market_cat], to_count)

        if prev_dswr_set is not None:
            up_added = sorted(list(primary_future_set - prev_dswr_set))
            up_removed = sorted(list(prev_dswr_set - primary_future_set))
            up_stable = len(primary_future_set & prev_dswr_set)
        else:
            up_added, up_removed, up_stable = [], [], len(primary_future_set)

        upcoming_changes = {
            'changed_count': len(up_added),
            'stable_count': up_stable,
            'total_count': len(primary_future_set),
            'added': [f'{x:02d}' for x in up_added],
            'removed': [f'{x:02d}' for x in up_removed],
        }

        zero_hit_days = first_win_dist['zero_day']
        pass_days_within_steps = sum(
            1 for d in day_audits.values()
            if not d.get('is_incomplete') and not d['has_fail']
        )
        fail_days_within_steps = completed_days - pass_days_within_steps
        within_4_days = sum(first_win_dist[s] for s in range(1, 5))
        draw_hit_rate = round((total_hits / total_draws * 100) if total_draws else 0, 1)

        tens_seq_all = [x // 10 for x in g_hist]
        ones_seq_all = [x % 10 for x in g_hist]
        tens_last5 = sorted(last_k_distinct_digits(tens_seq_all, 5))
        ones_recent5 = set(last_k_distinct_digits(ones_seq_all, 5))
        ones_avoid_last5 = sorted([d for d in range(10) if d not in ones_recent5])

        ones_zero_days = ones_first_win_dist['zero_day']
        ones_within_5 = sum(ones_first_win_dist[s] for s in range(1, 6))
        ones_draw_hit_rate = round((ones_total_hits / total_draws * 100) if total_draws else 0, 1)

        return JsonResponse({
            'mode': 'tens_ones',
            'target_steps': target_steps,
            'target_count': to_count,
            'next_market': next_market_cat,
            'next_index': latest_idx if latest_incomplete else (latest_idx + 1 if latest_idx is not None else 0),
            'accuracy': round((pass_days_within_steps / completed_days * 100) if completed_days else 0, 1),
            'draw_hit_rate': draw_hit_rate,
            'max_cont_miss': max_cont_miss,
            'numbers': sorted(list(primary_future_set)),
            'never_appeared': sorted([n for n in primary_future_set if n not in sequence]),
            'upcoming_by_market': upcoming_by_market,
            'digit_signals': {
                'tens_last5_unique': tens_last5,
                'ones_avoid_last5': ones_avoid_last5,
            },
            'day_audits': day_audits,
            'daily_changes': daily_changes[::-1],
            'ones_history': ones_history[::-1],
            'ones_summary': {
                'total_days': completed_days,
                'zero_hit_days': ones_zero_days,
                'pass_days': completed_days - ones_zero_days,
                'pass_rate': round(((completed_days - ones_zero_days) / completed_days * 100) if completed_days else 0, 1),
                'within_5_days': ones_within_5,
                'within_5_rate': round((ones_within_5 / completed_days * 100) if completed_days else 0, 1),
                'first_win_dist': ones_first_win_dist,
                'max_cont_miss': ones_max_cont_miss,
                'draw_hit_rate': ones_draw_hit_rate,
                'total_hits': ones_total_hits,
                'total_draws': total_draws,
            },
            'upcoming_changes': upcoming_changes,
            'first_win_dist': first_win_dist,
            'step_distribution': seq_step_dist,
            'history_length': len(g_hist),
            'audit_summary': {
                'total_days': completed_days,
                'zero_hit_days': zero_hit_days,
                'zero_hit_pass_days': completed_days - zero_hit_days,
                'zero_hit_pass_rate': round(((completed_days - zero_hit_days) / completed_days * 100) if completed_days else 0, 1),
                'within_4_days': within_4_days,
                'within_4_rate': round((within_4_days / completed_days * 100) if completed_days else 0, 1),
                'pass_days': pass_days_within_steps,
                'fail_days': fail_days_within_steps,
                'pass_rate': round((pass_days_within_steps / completed_days * 100) if completed_days else 0, 1),
                'fail_rate': round((fail_days_within_steps / completed_days * 100) if completed_days else 0, 1),
                'total_draws': total_draws,
                'total_hits': total_hits,
                'draw_hit_rate': draw_hit_rate,
            }
        })

    # 1. True Walk-Forward Simulation:
    # For every row, predict strictly using the history before that row
    row_validations = {}
    hits_list = []
    min_history = 10
    prev_wf_model = None
    daily_changes = []

    for pos, current_idx in enumerate(valid_indices):
        if pos < min_history:
            continue
        history_rows = [data_by_index[i] for i in valid_indices[:pos]]
        
        if mode == 'avoid':
            top_k = max(1, min(99, 100 - target_count))
            top_set = get_magic_set_fast(history_rows, top_k)
            predicted_set = set(range(100)) - top_set
        elif mode == 'solver':
            hist_seq = []
            for r in history_rows:
                hist_seq.extend(r)
            predicted_set = solve_step_minimal(hist_seq, target_steps, prev_set=prev_wf_model)
        else:
            predicted_set = get_magic_set_fast(history_rows, target_count)

        if prev_wf_model is not None:
            added_nums = sorted(list(predicted_set - prev_wf_model))
            removed_nums = sorted(list(prev_wf_model - predicted_set))
            stable_cnt = len(predicted_set & prev_wf_model)
        else:
            added_nums = []
            removed_nums = []
            stable_cnt = len(predicted_set)

        change_info = {
            'day': str(current_idx),
            'changed_count': len(added_nums),
            'stable_count': stable_cnt,
            'total_count': len(predicted_set),
            'added': [f'{x:02d}' for x in added_nums],
            'removed': [f'{x:02d}' for x in removed_nums]
        }
        daily_changes.append(change_info)

        actual_nums = data_by_index[current_idx]
        matched = [f"{x:02d}" for x in actual_nums if x in predicted_set]
        hits = len(matched)
        hits_list.append(hits)

        row_validations[str(current_idx)] = {
            'hits': hits,
            'matched': matched,
            'total': len(actual_nums),
            'preds': [f"{x:02d}" for x in sorted(list(predicted_set))],
            'changes': change_info
        }
        prev_wf_model = predicted_set

    # 2. Future numbers for upcoming next game using 100% available data
    all_rows = [data_by_index[i] for i in valid_indices]
    if mode == 'avoid':
        top_k = max(1, min(99, 100 - target_count))
        top_set = get_magic_set_fast(all_rows, top_k)
        future_set = set(range(100)) - top_set
    elif mode == 'solver':
        future_set = solve_step_minimal(sequence, target_steps, prev_set=prev_wf_model)
    else:
        future_set = get_magic_set_fast(all_rows, target_count)

    if prev_wf_model is not None:
        up_added = sorted(list(future_set - prev_wf_model))
        up_removed = sorted(list(prev_wf_model - future_set))
        up_stable = len(future_set & prev_wf_model)
    else:
        up_added = []
        up_removed = []
        up_stable = len(future_set)

    upcoming_changes = {
        'changed_count': len(up_added),
        'stable_count': up_stable,
        'total_count': len(future_set),
        'added': [f'{x:02d}' for x in up_added],
        'removed': [f'{x:02d}' for x in up_removed]
    }

    # Performance of the generated future_set across all rows
    set_row_hits = []
    for idx in valid_indices:
        r_nums = data_by_index[idx]
        hits = sum(1 for x in r_nums if x in future_set)
        set_row_hits.append(hits)

    set_zero_hits = set_row_hits.count(0)
    set_one_hits = set_row_hits.count(1)
    set_two_plus_hits = sum(1 for h in set_row_hits if h >= 2)
    set_avg_hits = sum(set_row_hits) / len(set_row_hits) if set_row_hits else 0

    zero_hits = hits_list.count(0)
    one_hits = hits_list.count(1)
    two_plus_hits = sum(1 for h in hits_list if h >= 2)
    avg_hits = sum(hits_list) / len(hits_list) if hits_list else 0

    # Step distribution across sequence for solver
    step_distribution = {}
    max_streak = 0
    if mode == 'solver':
        c_streak = 0
        step_distribution = {i: 0 for i in range(1, target_steps + 1)}
        fails_count = 0
        for x in sequence:
            if x in future_set:
                st = c_streak + 1
                if st <= target_steps:
                    step_distribution[st] += 1
                else:
                    fails_count += 1
                c_streak = 0
            else:
                c_streak += 1
                if c_streak > max_streak:
                    max_streak = c_streak
        step_distribution['fail'] = fails_count

    return JsonResponse({
        'mode': mode,
        'target_steps': target_steps if mode == 'solver' else None,
        'step_distribution': step_distribution,
        'max_losing_streak': max_streak,
        'numbers': sorted(list(future_set)),
        'never_appeared': sorted([n for n in future_set if n not in sequence]),
        'row_validations': row_validations,
        'daily_changes': daily_changes[::-1],
        'upcoming_changes': upcoming_changes,
        'history_length': len(sequence),
        'row_stats': {
            'zero_hits': set_zero_hits if mode == 'solver' else zero_hits,
            'one_hits': set_one_hits if mode == 'solver' else one_hits,
            'two_plus_hits': set_two_plus_hits if mode == 'solver' else two_plus_hits,
            'avg_hits': round(set_avg_hits if mode == 'solver' else avg_hits, 2),
            'total_rows': len(set_row_hits) if mode == 'solver' else len(hits_list),
        },
        'set_coverage_stats': {
            'zero_hits': set_zero_hits,
            'one_hits': set_one_hits,
            'two_plus_hits': set_two_plus_hits,
            'avg_hits': round(set_avg_hits, 2),
            'total_rows': len(set_row_hits)
        },
        'walk_forward_stats': {
            'zero_hits': zero_hits,
            'one_hits': one_hits,
            'two_plus_hits': two_plus_hits,
            'avg_hits': round(avg_hits, 2),
            'total_rows': len(hits_list)
        }
    })
