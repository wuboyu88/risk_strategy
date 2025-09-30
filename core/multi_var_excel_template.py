import copy
import numpy as np

# 1.3 测算测算结果自动化输出函数
# 总标题格式
title_format = {'bold': True, 'font_name': 'Arial', 'font_size': 12, 'font_color': 'white',
                'top_color': '#44546A', 'bottom_color': '#44546A', 'left_color': '#44546A',
                'right_color': '#44546A', 'bg_color': '#44546A'}

# 副标题格式
subtitle_format = {'border': True, 'font_size': 9, 'font_name': 'Arial', 'font_color': 'white',
                   'left_color': 'white', 'right_color': 'white', 'bg_color': '#44546A',
                   'align': 'center', 'valign': 'vcenter'}

# 表格正文
body_text_format_01 = {'border': True, 'font_size': 8, 'font_name': 'Arial',
                       'bg_color': '#D1D1D1', 'top_color': 'white',
                       'bottom_color': 'white', 'left_color': 'white',
                       'right_color': 'white', 'align': 'center', 'valign': 'vcenter'}

# 正文为百分比
body_text_per_format_01 = copy.deepcopy(body_text_format_01)
body_text_per_format_01['num_format'] = '0.00%'

# 表格正文
body_text_format_02 = {'border': True, 'font_size': 8, 'font_name': 'Arial',
                       'bg_color': '#E3E3E3', 'top_color': 'white',
                       'bottom_color': 'white',
                       'left_color': 'white',
                       'right_color': 'white',
                       'align': 'center', 'valign': 'vcenter'}

# 正文左对齐、百分比
body_text_left_format_02 = copy.deepcopy(body_text_format_02)
body_text_left_format_02['align'] = 'left'
body_text_per_format_02 = copy.deepcopy(body_text_format_02)
body_text_per_format_02['num_format'] = '0.00%'

# 表格正文
body_text_format_03 = {'bold': True, 'font_name': 'Arial', 'font_size': 8, 'font_color': 'black'}


def get_same_len(x):
    """
    自动获取单元格内容的length，如果包含汉字，则一个汉字计数为2，如果是英文，则计数为1
    :param x:       输入内容
    :return:        字符串长度
    """
    import re
    if type(x) != str:
        x = str(x)
    l = list(x)
    num = 0
    for i in l:
        if re.match('[\u4e00-\u9fa5]+', i):
            num = num + 2
        else:
            num = num + 1
    return num


def get_max_len(data, n_rows, n_cols, max_len=60):
    """
    自动为每一列数据匹配合适的长度
    :param data:       输入数据框
    :param n_rows:      数据框行数
    :param n_cols:      数据框列数
    :param max_len:    每一列数据输出时候最大长度
    :return:           excel中每一列对应的长度
    """
    data = data.fillna('')
    res = []
    res1 = []
    column = data.columns
    for i in range(len(column)):
        x = column[[i]][0]
        res1.append(get_same_len(x))
    res2 = []
    for i in range(n_cols):
        tmp = []
        for j in range(n_rows):
            tmp.append(get_same_len(data.iloc[j, i]))
        tmp = max(tmp)
        if tmp > max_len:
            tmp = max_len
        res2.append(tmp * 0.73684)
    for i, j in zip(res1, res2):
        res.append(max(i, j))
    return res


def get_summary(wb, data, sheet_name, start=0):
    """
    多维度策略分析步骤&分析结果汇总输出
    :param wb:         excel 文件
    :param data:       待输出数据
    :param sheet_name:  sheet_name
    :param start:      从第1+start行或列输出分析结果
    :return:           输出的excel分析结果文档
    """
    ws = wb.add_worksheet(sheet_name)
    column = data.columns
    n_rows, n_cols = data.shape
    body_text_title = wb.add_format(subtitle_format)
    body_title = wb.add_format(title_format)
    body_text_xunhuan2 = wb.add_format(body_text_left_format_02)
    body_text_xunhuan2_per = wb.add_format(body_text_per_format_02)
    body_text_red = wb.add_format(subtitle_format)
    body_text_red.set_font_color('red')
    body_text_pink = wb.add_format(body_text_format_03)
    body_text_pink.set_bg_color('#F2DCE5')
    body_text_pink.set_text_wrap('True')
    body_text_pink.set_align('vcenter')
    body_text_blue = wb.add_format(body_text_format_03)
    body_text_blue.set_bg_color('#DAEEF3')
    body_text_red_xifen = wb.add_format(subtitle_format)
    body_text_red_xifen.set_font_color('red')
    ws.hide_gridlines({'option': 1})
    ws.merge_range(1 + start, 1, 1 + start, n_cols + 4, sheet_name, body_title)
    ws.set_column(0, 0, 2)
    ws.set_column(1, 1, 4)
    ws.set_row(start + 2, 18)
    ws.set_row(start + 3, 140)
    ws.set_row(start + 4, 18)
    ws.set_row(start + 5, 40)
    remark1 = '1.基于决策树算法进行多维度策略测算'
    remark2 = '''
           (1) 构建多维度策略变量池(以下2种情况是或的关系)
           a.基于单维度策略测算文档，抽取标签1等于Y且标签3等于N的变量放入多维度策略变量池；
           b.如果未进行单维度策略测算，可直接将所有变量放入多维度策略变量池；
           (2) 对变量池中变量进行筛选
           a.分析建模变量的众数占比、皮尔逊相关系数等指标，对于众数占比大于某一阈值（如0.85）变量进行剔除，对于皮尔逊相关系数大于某一阈值(如0.9）的变量，随机剔除一个；
           (3) 基于最终筛选的变量构建决策树          
           若最终筛选的变量数为N，每次从N中筛选K（K<=N，K默认取3，建议K取2-4，若取值太大，构建的规则复杂度较高，不利于解释、维护和部署）个变量构建决策树，决策树构建完成后，基
           于决策树的复杂程度决定是否进行剪枝；
           (4) 筛选满足条件的规则集
           在步骤3中，每棵决策树都由若干条规则集组成，抽取每棵决策树的规则集，抽取完成后筛选bad_rate（通常bad_rate取值为建模样本bad_rate的3倍及以上）满足一定阈值的规则进行输出
           输出结果参考《1.多维度策略测算结果汇总》
           '''
    remark3 = '2.解析基于决策树筛选的多维度策略，筛选满足预设条件的多维度策略进入待泛化规则集'
    remark4 = '''
           从决策树规则集中抽取的满足条件的多维度策略可读性不强，需解析成更易读的格式，基于解析结果筛选最终进行泛化的多维度策略
           输出结果参考《2.多维度策略解析和筛选》
           '''
    ws.merge_range(start + 2, 1, start + 2, n_cols + 4, remark1, body_text_blue)
    ws.merge_range(start + 3, 1, start + 3, n_cols + 4, remark2, body_text_pink)
    ws.merge_range(start + 4, 1, start + 4, n_cols + 4, remark3, body_text_blue)
    ws.merge_range(start + 5, 1, start + 5, n_cols + 4, remark4, body_text_pink)
    ws.set_row(start + 6, 10)
    data = data.replace(np.inf, 'inf')
    data = data.fillna('')
    data = data.replace(-np.inf, '-inf')
    body_text_title.set_text_wrap('True')
    for j in range(n_cols):
        ws.write(start + 7, 1 + j + 2, column[j], body_text_title)
    for i in range(n_rows):
        for j in range(n_cols):
            value = data.iloc[i][j]
            if '之比' in column[j] or '占比' in column[j] or 'rate' in column[j]:
                ws.write(i + start + 8, j + 1 + 2, value, body_text_xunhuan2_per)
            else:
                ws.write(i + start + 8, j + 1 + 2, value, body_text_xunhuan2)


def std_result_output(wb, sheet_name, data, offset):
    """
    多维度策略测算结果输出
    :param wb:         excel 文件
    :param sheet_name:  sheet_name
    :param data:       待输出数据
    :param offset:     控制excel中数据输出位置
    :return:           输出的excel分析结果文档
    """
    n_rows, n_cols = data.shape
    body_text_title = wb.add_format(subtitle_format)
    body_text_center1 = wb.add_format(body_text_format_01)
    body_text_percent1 = wb.add_format(body_text_per_format_01)
    body_text_center2 = wb.add_format(body_text_format_02)
    body_text_percent2 = wb.add_format(body_text_per_format_02)
    ws = wb.add_worksheet(sheet_name)
    ws.freeze_panes(2, 7)
    ws.autofilter(offset, offset, offset, n_cols - 1)
    ws.hide_gridlines({'option': 1})
    ws.set_column(0, 0, 2)
    column = data.columns
    need_len = get_max_len(data=data, n_rows=n_rows, n_cols=n_cols, max_len=40)
    for i in range(len(need_len)):
        ws.set_column(i + offset, i + offset, need_len[i])
    data = data.replace(np.nan, '')
    data = data.replace(np.inf, 'Inf')
    for j in range(n_cols):
        ws.write(offset, j, column[j], body_text_title)
    for i in range(n_rows):
        for j in range(n_cols):
            value = data.iloc[i][j]
            seq = int(data.iloc[i]['Seq'])
            if seq % 2 == 1:
                if '占比' in column[j] or '率' in column[j]:
                    ws.write(i + offset + 1, j, value, body_text_percent1)
                else:
                    ws.write(i + offset + 1, j, value, body_text_center1)
            else:
                if '占比' in column[j] or '率' in column[j]:
                    ws.write(i + offset + 1, j, value, body_text_percent2)
                else:
                    ws.write(i + offset + 1, j, value, body_text_center2)
