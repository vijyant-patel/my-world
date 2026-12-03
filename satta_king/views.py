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
    mode = request.GET.get('mode', 'hit') # 'hit', 'avoid', 'solver', or 'audit'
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
