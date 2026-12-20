# gma 的 docstring 约定

下面这些规则说明 `gma` 里每个 docstring 怎么写。它们是整个包过了一遍之后的结
果，不是提案：新加的模块、方法、参数，读起来要和旁边已有的代码一致。

有两点比单条规则更重要。第一，docstring 会被 `help()` 和本项目的 API 页面渲
染，所以它是排版，不是散文——文字没对齐，页面上就是一张破表。第二，这些约定
的意义在于读者不必逐行扫描：摘要、参数、可选参数、返回、示例，永远按这个顺序
出现，同一个位置总能找到同一样东西。

## 框架

引号用 `'''`，不用 `"""`。开引号、正文每一行、闭引号都从同一列开始：

```python
def buffer(self, distance = 10, side = 'Both'):
    '''
    Creates buffer polygons around features.
    ...
    '''
```

正文不要比引号再往右缩。为了让文字"看着居中"而右推四列，正是文件里闭引号错位
的来源，也会让改一个词的 diff 看起来像整段重排。

首行是一句以句号结尾的话。它就是单行提示里显示的那句，必须能独立成立：不写
"见下文"，不接第二句，不带参数。

开引号后不空行，闭引号前也不空行。

## 段落

段落按下面的顺序出现，每个标题下面跟一条横线，横线长度等于标题本身，最少八
个：

| 段落 | 横线 | 放什么 |
| --- | --- | --- |
| `Parameters` | 10 | 没有默认值的参数 |
| `Optional` | 8 | 有默认值的参数 |
| `Attributes` | 10 | 构造函数挂在对象上的成员，仅类 |
| `Returns` | 8 | 一行类型加说明 |
| `Note` | 8 | 一条会改变结果读法的提醒 |
| `References` | 10 | 算法出处 |
| `Examples` | 8 | 照抄就能跑的片段 |

表里还没出现过的标题，横线取词长，不足八个按八个，这样横线永远不会漂移。

会是空的一节直接不写；横线永远不省。`Parameters` 和 `Optional` 故意分开——这
个划分让读者一眼看出哪些必须传。

`Note` 只写一小段，不是第二篇讨论——如果要写两段，其中一段应该放进它所属参
数的说明里。

`Attributes` 列的是构造函数放到对象上的东西。构造函数从 `**kwargs` 里取走的
关键字，按"有默认值的参数"记在 `Optional` 下：它的行为就是那样，而 docstring
是唯一能查到它的位置。

## 参数行

分隔符由段落决定，不由参数决定：

| 段落 | 写法 | 例子 |
| --- | --- | --- |
| `Parameters` | `name: type.` | `pre: array.` |
| `Optional` | `name = type. Default x.` | `scale = int. Default 1.` |
| `Attributes` | `name: type.` | `info: pandas.DataFrame.` |

`name` 是真实的参数名，小写，与签名里完全一致。说明写在下一行，比参数名右四
列；同一个参数的第二段仍停在这个缩进。

同级段落之间一定空一行。一条说明里的选项列表——`SPI` 那十种分布、四种拟合准
则——是一叠段落，每个选项一行，右八列，后面空一行再接它右十二列的说明。不空
行写出来，选项就挤成一块：

```
distribution = str. Default 'Gamma'.
    Distribution fitted to the accumulated series:

        'Gamma': two parameters, lower-bounded and right-skewed.

        'Fisk': three parameters, the log-logistic restricted to one sign
            of skewness.
```

`Optional` 下每一条都要写默认值，必需参数不许出现在那里。需要翻开签名才知道
默认值的读者，等于 docstring 帮了倒忙。

`*others` 和 `**kwargs` 单独占一行，说明写下一行。写在行内会读成一个名字古怪
的参数。

## Returns

一行类型，然后说明右四列：

```
Returns
--------
Layer
    The result layer.
```

旧的一行式 `Type: X.` 和 `A --> B` 不再使用；它们把类型和说明挤进同一格，装不
下多行描述。

## 类 docstring

类上只留一行摘要，别的都不写。`Parameters`、`Optional`、`Examples` 放在
`__init__` 上，按这个顺序，`Examples` 最后——读者读完摘要打开的就是这个对象，
构造签名也在那里。

## 语言

`help()` 里能看到的 docstring 用英文，由它们生成的 API 页面也是英文。注释和
`_algos` 内部私有 helper 的 docstring 可以用中文，它们不出源码。

描述 `gma` 就用自己的话说：不提上游项目的名字，不给它们文档的链接，不写"某某
的封装"。对本包的读者来说，这些算法就是 `gma` 做的事。

## 源码格式

每行 88 列以内，没有行尾空白和 Tab。站点里的片段更紧——72 列——因为代码块一
旦横向滚动，示例要说明的那个行尾就看不见了。

88 是上限，不是"差一点就停"的目标：docstring 的段落铺到上限，只在句子结束、
新条目开始、空行分隔处断开；一句话放得下一行，就不要让它断成两行。代码里折开
的语句，续行对齐开括号后一列；对齐会把内容顶出 88 列时，退回 `indent + 4`。本
来就一项一行的表——`dict(...)` 的选项表、参数表——保持原形状，不要灌成一条长
行。

中文是例外：中文的 docstring 和注释保留人工断行，不铺到上限，因为断点会落在词
中间，比短一行更难读。

`if flag == True:` 写成 `if flag:`，`x != None` 写成 `x is not None`，裸
`except:` 写成 `except Exception:`。不要可变默认值（`{}`、`[]`）：默认给
`None`，容器在函数里建。

## 完整示例

上面所有规则集中在一个方法里——照这个形状写：

```python
def buffer(self, distance = 10, side = 'Both', **kwargs):
    '''
    Creates buffer polygons around input features.

    Optional
    --------
    distance = float. Default 10.
        Buffer distance around the features.

    side = str. Default 'Both'.
        Sides of the input features that will be buffered. May be
        'Both', 'Left' or 'Right'.

    **kwargs
        Other parameters of the translation.

    Returns
    --------
    Layer
        The result layer.

    Examples
    --------
    >>> from gma import gio, sample_data
    >>> ly = gio.OpenVector(sample_data.path('counties'))
    >>> ly.buffer(300)
    '''
```

## 检查清单

* 引号用 `'''`，正文与引号齐平，首行一句话摘要。
* 段落按序——`Parameters`、`Optional`、`Attributes`、`Returns`、`Note`、
  `References`、`Examples`——横线长度与标题字数相同。
* `Parameters` 下写 `name: type.`；`Optional` 下写 `name = type. Default x.`；
  `Attributes` 下写 `name: type.`。
* `*others` / `**kwargs` 独占一行，说明写下一行。
* `Returns` 用一行类型加说明。
* 类 docstring 只留一行，其余放 `__init__`。
* 88 列，无行尾空白，无可变默认值。散文铺满宽度；续行对齐开括号，对齐不下时
  用 `indent + 4`。
