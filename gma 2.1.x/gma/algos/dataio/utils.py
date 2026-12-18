# -*- coding: utf-8 -*-

from .base import GetDriverByName, get, check, np, env, Iterable
from .dtype import GetRasterDataTypeCode

def calFun(in_ar): 
    return 
    
def vrtRasterFun(in_ar, out_ar, xoff, yoff, xsize, ysize, raster_xsize, raster_ysize, buf_radius, 
                 gt, **kwargs):
    
    res = calFun(in_ar) 
    if res is None:
        return
    nodata = kwargs.get('nodata', None)
    if nodata:
        nodata = float(nodata)
        mask = in_ar[0] != nodata
        out_ar[mask] = res[mask]
    else:
        out_ar[:] = res
        
def GetResolution(Resolution):
    
    if isinstance(Resolution, (int, float)):
        ResolutionX = ResolutionY = check.ValueType(Resolution, 'preal')
    elif isinstance(Resolution, Iterable):
        Resolution = [check.ValueType(R, 'preal') for R in Resolution[:2]]
        L = len(Resolution)
        if L == 1:
            ResolutionX = ResolutionY = Resolution[0]
        else:
            ResolutionX, ResolutionY = Resolution
    elif Resolution is None:
        ResolutionX = ResolutionY = None
    else:
        raise ValueError(f'Incorrect resolution:{Resolution}!')
        
    return ResolutionX, ResolutionY
    
def CreateVectorEx(Output = None, Format = None):
    ''''''
    if Format is None:
        Format = env.GeoConfig.get("VeFormat", 'GPKG')

    VeFormat = get.GetVectorFormat(Format)
    if Output is None:
        Path = _MEMTempPath(VeFormat.Extension)
    else:
        Path = check.ParentPath(Output, Format)    

    Driver = GetDriverByName(VeFormat.Name)
    BaseDataSet = Driver.create(Path, 0, 0, 0, 0,
                                options = VeFormat.VLCOptions)

    return BaseDataSet

def CreateRasterEx(Shape = (1, 512, 512), Output = None, Format = None, 
                   DataType = 'Float32'):
    ''''''
    if Format is None:
        Format = env.GeoConfig.get("RaFormat", 'GTiff')   
    RaFormat = get.GetRasterFormat(Format)
    
    if Output is None:
        Path = _MEMTempPath(RaFormat.Extension)
    else:
        Path = check.ParentPath(Output, Format)

    Bands, Rows, Columns = Shape
    # 创建数据集
    Driver = GetDriverByName(RaFormat.Name)
    BaseDataSet = Driver.create(Path, Columns, Rows, Bands,
                                GetRasterDataTypeCode(DataType),
                                options = RaFormat.RCOptions)

    return BaseDataSet

############################################## 随机名称
characters = list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')

def _RandintName(Size = 6): 

    # 随机选择6个字符
    random_chars = np.random.choice(characters, size = Size)
    # 将结果转换为字符串
    result = ''.join(random_chars)
    
    return result

def _MEMTempPath(EXT = ''):
    '''Temp layer file path in work space. -> str'''
    if EXT is None:
        TempFormat = env.GeoConfig.get("VeFormat", 'GPKG')
        from ..format.get import GetVectorFormat
        TempDriver = GetVectorFormat(TempFormat)
        EXT = TempDriver.Extension
        
    return f'{env.WorkSpace}/{_RandintName()}{EXT}'

####################### jupyter 用
def getSel(countX, max_l):
    if countX > max_l:
        l = max_l
        half_of_max = max_l // 2
        sels0 = (0, half_of_max)
        if max_l % 2 == 0:
            sels2 = (countX - half_of_max + 1, countX)
        else:
            sels2 = (countX - half_of_max, countX)
        sels = [sels0, sels2]
    else:
        l = countX
        sels = [(0, countX), (0, 0)]
    return sels, l 

def getSelFromList(selRange, allSel):
    sel = allSel[slice(*selRange[0])]
    selRange1 = selRange[1]
    if selRange1 != (0, 0):
        sel += ['...'] + allSel[slice(*selRange1)]
    return sel

def get_indices(indices):

    type0 = range
    if isinstance(indices, range):
        ind = indices
    elif isinstance(indices, slice):
        ind = range(indices.stop)[indices]
    else:
        if isinstance(indices, (tuple, list)):
            ind = indices
        elif isinstance(indices, (np.ndarray)):
            ind = indices.flatten().tolist()
        else:
            ind = [indices]

        type0 = type(ind[0])
        if type0 not in (int, str):
            raise ValueError(f'Invalid indices type: {type0}!')
        error = [i for i in ind if not isinstance(i, type0)]
        if error:
            raise ValueError(f'The data types are different for all items!') 
        
    return ind, type0

pstyle = '''
<style>
.container {
   display: flex;
   gap: 50px;
   align-items: flex-start;
}
.base_info {
    font-size:11.5px;
    color:#696969;
    font-style:italic;
    text-overflow:ellipsis;
    overflow:hidden;
    white-space:nowrap;
}
.data_type {
    font-size:12px;
}

.img {
    border: 1px solid lightgray;
}
</style>
'''
class GMAHTMLTable:
    def __init__(self, columnSize = 5, indexSize = 1, flex = False):
        self.base = []
        self.head = []
        self.data = []
        self.type = []
        self.text = []
        self.cont = []

        self.templHead = f'<tr>{"<th>%s</th>"*(columnSize+indexSize)}</tr>'
        self.templType = f'<tr>{"<td></td>"*indexSize}{"""<td class="data_type">%s</td>"""*columnSize}</tr>'
        self.templRow = f'<tr>{"<th>%s</th>"*indexSize}{"<td>%s</td>" * columnSize}</tr>'
        self.templText = '<p>%s</p>'
        
        cont = ' class="container"' if flex else ""
        self.templTable = f'<div{cont}>%s</div>'
        
    def set_base_info(self, baseInfo = {}):
        if baseInfo:
            infos = '&emsp;'.join([f'<strong>{bn}: </strong>{bv}' for bn, bv in baseInfo.items()])
            self.base = (f'<p class="base_info">&ensp;%s</p>') % infos
            
    def addType(self, types):
        self.type.append(self.templType % tuple(types))
    
    def addHead(self, head):
        self.head.append(self.templHead % tuple(head))
        
    def addRow(self, row):
        self.data.append(self.templRow % tuple(row))
        
    def addText(self, text):
        self.text.append(self.templText % text)

    def addContainer(self, data):
        self.cont.append(data)

    def _repr_html_(self):
        return self.to_html()
    
    def to_html(self):

        base = ''.join(self.base)

        dtype = ''.join(self.type)
        head = '<thead>%s</thead>' % (dtype + ''.join(self.head))
        data = '<tbody>%s</tbody>' % ''.join(self.data)
        
        text = ''.join(self.text)
        cont = ''.join(self.cont)

        table = self.templTable % (f'<table>{head}{data}</table>' + cont)

        return pstyle + base + table + text
    


    
