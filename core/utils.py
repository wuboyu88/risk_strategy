import pandas as pd
import numpy as np
from sklearn.tree import _tree

'''
1.规则泛化分析涉及到的计量相关的函数
'''

def get_cv(x):
    """
    # 1.1计算离散系数
    """
    m = np.mean(x)
    if m == 0:
        return None
    else:
        return np.std(x) / np.mean(x)


def cv_type(x):
    """
    1.2基于离散系数判断数据稳定性
    """
    if x < 0.15:
        return '非常稳定'
    elif x < 0.4:
        return '相对稳定'
    elif x < 0.75:
        return '不稳定'
    else:
        return '极不稳定'


def get_mean(x):
    """
    1.3求均值
    """
    try:
        return sum(x) / float(len(x))
    except ZeroDivisionError as e:
        print(f'Error: {e}')
        return None


def get_trend(data, method=get_mean, key='', flag=None):
    """
    1.4判断数据趋势
    :param data: 需要判断的数据,list类型或者dataframe类型
    :param flag: ['高','低'] 或者 ['快','慢']
    :param method: 次数对应求和,速度对应平均
    :param key:默认为None,如果传入数据为dataframe,则需要指定key,但是必须从小到大排好顺序
    :return: 不同趋势
    """
    if flag is None:
        flag = ['高', '低']
    if len(data) == 0:
        print('没有数据,无法判断')
        return None
    if isinstance(data, pd.DataFrame):
        if key is not None:
            data = list(data[data[key].notnull()][key])
        else:
            print('没有指定需要判断趋势的列名')
            return None
    if len(data) == 0:
        return '无数据'
    elif len(data) == 1:
        print('传入的数据只有单一个值,无法比较趋势')
        return '无趋势'
    elif len(data) > 4:
        n1 = len(data) // 4
        n2 = len(data) % 4
        k1 = n1
        k2 = 2 * n1 + (1 if n2 >= 3 else 0)
        k3 = k2 + n1 + (1 if n2 >= 2 else 0)
        x = [method(data[0:k1]), method(data[k1:k2]), method(data[k2:k3]), method(data[k3:])]
    else:
        x = data
    try:
        x.pop(x.index(None))
    except:
        pass
    cmax = max(x)
    cmin = min(x)
    cv = get_cv(x)
    if cv < 0.15:
        return '平稳'
    elif len(x) == 2:
        if cmax == x[0]:
            return '%s→ %s' % (flag[0], flag[1])
        else:
            return '%s→ %s' % (flag[1], flag[0])
    elif len(x) == 3:
        if cmax == x[1]:
            return '%s→ %s→ %s' % (flag[1], flag[0], flag[1])
        elif cmin == x[1]:
            return '%s→ %s→ %s' % (flag[0], flag[1], flag[0])
        elif cmax == x[0] and cmin == x[2]:
            return '%s→ %s' % (flag[0], flag[1])
        else:
            return '%s→ %s' % (flag[1], flag[0])
    else:
        if cmax == x[1] or cmax == x[2]:
            return '%s→ %s→ %s' % (flag[1], flag[0], flag[1])
        elif cmin == x[1] or cmin == x[2]:
            return '%s→ %s→ %s' % (flag[0], flag[1], flag[0])
        elif cmax == x[0] and cmin == x[3]:
            return '%s→ %s' % (flag[0], flag[1])
        else:
            return '%s→ %s' % (flag[1], flag[0])


def calculate_var_lift(data, data_sub, hit_flag, flag_name, cut_point, direction):
    """
    1.5计算lift
    :param data: 全量样本
    :param data_sub: 满足条件的样本
    :param hit_flag: 触碰标签
    :param flag_name: string 需要计算lift的列名
    :param cut_point
    :param direction
    """
    if '>' in direction:
        data_hit = data_sub[data_sub[hit_flag] > cut_point] if len(data_sub) > 0 else data_sub
    else:
        data_hit = data_sub[data_sub[hit_flag] <= cut_point] if len(data_sub) > 0 else data_sub
    bad = len(data_hit[data_hit[flag_name] == 1]) if len(data_hit) > 0 else np.nan
    hit_bad_rate = bad / len(data_hit) if len(data_hit) > 0 else np.nan
    bad = len(data[data[flag_name] == 1])
    all_hit_bad_rate = bad / len(data) if len(data) > 0 else np.nan
    return hit_bad_rate / all_hit_bad_rate if all_hit_bad_rate > 0 else np.nan


def calculate_var_odds(data, data_sub, hit_flag, flag_name, cut_point, direction):
    """
    1.6计算odds ratio
    :param data: DataFrame 成熟的样本子集的补集(未触碰所有样本)
    :param data_sub : 成熟的样本子集（如某个省份的数据集）
    :param hit_flag: 触碰标签，其实就是变量名
    :param flag_name: string 需要计算odds ratio的列名，其实就是target
    :param cut_point
    :param direction
    :return 有点类似于WOE中去掉ln的部分，即该箱的坏比好/总体的坏比好
    """
    if '>' in direction:
        data_hit = data_sub[data_sub[hit_flag] > cut_point] if len(data_sub) > 0 else data_sub
    else:
        data_hit = data_sub[data_sub[hit_flag] <= cut_point] if len(data_sub) > 0 else data_sub
    bad = len(data_hit[data_hit[flag_name] == 1]) if len(data_hit) > 0 else np.nan
    good = len(data_hit[data_hit[flag_name] != 1]) if len(data_hit) > 0 else np.nan
    hit_bad_good_rate = bad / good if good > 0 else np.nan
    bad_no_hit = len(data[data[flag_name] == 1])
    good_no_hit = len(data[data[flag_name] != 1])
    no_hit_bad_good_rate = bad_no_hit / good_no_hit if good_no_hit > 0 else np.nan
    return hit_bad_good_rate / no_hit_bad_good_rate if no_hit_bad_good_rate > 0 else np.nan


def add_serial_number(df_circle):
    #加一列序号
    cols = df_circle.columns.tolist()
    df_circle['序号'] = 1
    for i, j in enumerate(list(df_circle['规则名称'].unique())):
        df_circle.loc[df_circle['规则名称'] == j, '序号'] = i + 1
    col1 = ['序号']
    col1.extend(cols)
    df_circle = df_circle[col1]
    return df_circle

# 决策树规则自动抽取
def predict_value(my_tree):
    """
    输出每条决策树规则对应的最终预测值函数
    :param my_tree: 决策树对象
    :return:     决策树不同决策流对应的预测值，也即bad_rate
    """
    value_list = []
    tree_ = my_tree.tree_

    def recurse(node, depth):
        if tree_.feature[node] != _tree.TREE_UNDEFINED:
            recurse(tree_.children_left[node], depth + 1)
            recurse(tree_.children_right[node], depth + 1)
        else:
            value_list.append(tree_.value[node][0][0])

    recurse(0, 1)
    return value_list


def extract_tree_rules(tree, feature_names):
    """
    决策树规则抽取和解析函数
    :param tree:             决策树对象
    :param feature_names:    构建决策树使用的特征名称
    :return:                 决策树规则抽取结果
    """
    left = tree.tree_.children_left
    right = tree.tree_.children_right
    threshold = tree.tree_.threshold
    features = [feature_names[i] for i in tree.tree_.feature]
    index_list = np.argwhere(left == -1)[:, 0]
    value_list = predict_value(tree)

    def decision_flow_extract(left_node, right_node, child_node, d_flow=None):
        """
        :param left_node:    数组格式，决策树左子节点id
        :param right_node:   数组格式，决策树右子节点id
        :param child_node:   子节点id
        :param d_flow:  子节点决策流
        :return:        子节点对应的决策流
        """
        if d_flow is None:
            d_flow = [child_node]
        if child_node in left_node:
            parent = np.where(left_node == child_node)[0].item()
            split = 'le'
        else:
            parent = np.where(right_node == child_node)[0].item()
            split = 'rg'
        d_flow.append((parent, split, threshold[parent], features[parent]))
        if parent == 0:
            d_flow.reverse()
            return d_flow
        else:
            return decision_flow_extract(left_node, right_node, parent, d_flow)

    rule_list = []
    left_symbol = '<='
    right_symbol = '>'
    for j, child in enumerate(index_list):
        clause = ''
        for node in decision_flow_extract(left, right, child):
            if len(str(node)) < 3:
                continue
            i = node
            if i[1] == 'le':
                sign = left_symbol
            else:
                sign = right_symbol
            clause = clause + i[3] + sign + str(i[2]) + ' and '
        clause = clause[:-4] + ' bad_rate:' + str(round(value_list[j], 2))
        rule_list.append(clause)
    return rule_list


def get_appropriate_model_params(num_sample, target):
    """
    根据数据集样本的大小获取合适的模型参数
    :param num_sample:  样本数
    :param target:      目标变量类型，限定为fpd_30_act和mob3_dpd_30_act
    :return:            min_samples_split, min_samples_leaf
    """
    if target == 'fpd_30_act':
        min_samples_split = int(num_sample/ 50) if int(
            num_sample / 50) >= 45 else 45
        min_samples_leaf = int(num_sample / 100) if int(
            num_sample / 100) >= 30 else 30
    elif target == 'mob3_dpd_30_act':
        min_samples_split = int(num_sample / 50) if int(
            num_sample / 50) >= 40 else 40
        min_samples_leaf = int(num_sample/ 80) if int(
            num_sample / 80) >= 25 else 25
    else:
        return None
    return min_samples_split, min_samples_leaf
