# -*- coding: utf-8 -*-
import xml.etree.ElementTree as ET
from .. import gio, etools
import numpy as np

class XMLMeta:
    def __init__(self, xml_path):
        root = ET.parse(xml_path).getroot()
        self._parse_(root)

    def _parse_(self, element):
        for child in element:
            name = child.tag
            if len(child) == 0:
                text = child.text.strip() if child.text else None
                setattr(self, name, text)
            else:
                sub = type(self).__new__(type(self))
                sub._parse_(child)
                setattr(self, name, sub)

class GF1_PMS:

    def __init__(self, infile, **kwargs):
        self._ds = gio.open_raster(infile, **kwargs)

    @property
    def _xml(self):
        xml_opt = getattr(self, '_xml_opt', '')
        if xml_opt:
            return xml_opt
        xml = '.'.join(self._ds.link.split('.')[:-1]) + '.xml'
        self._xml_opt = XMLMeta(xml)
        return self._xml_opt
    
    def radiometric_calibration(self, out_file = None, **kwargs):
        bands = self._ds.shape[0]
        xml_metadata = self._xml
        if 'AGain' in kwargs:
            AGain = kwargs['AGain']
        else:
            AGain = eval(getattr(xml_metadata, 'AbsCeof', '1,' * bands))
            
        if 'AOffset' in kwargs:
            AOffset = kwargs['AOffset']
        else:
            AOffset = eval(getattr(xml_metadata, 'AOffset', '0,' * bands))

        AGain = np.atleast_1d(AGain)[:, None, None]
        AOffset = np.atleast_1d(AOffset)[:, None, None]
        
        def agg_fun(ar):
            return ar * AGain + AOffset
        
        ds_mss_rc = self._ds.algebraic(agg_fun, out_dst = out_file)

        ## 保留元数据
        ds_mss_rc.set_metadata(self._ds.metadata)
        self._ds = ds_mss_rc
        
        return self._ds
        
    def orthorectification(self, out_file = None, dem = None, **kwargs):
        ds_mss_ortho = etools.orthorectification(self._ds, out_file, dem = dem, **kwargs)
        self._ds = ds_mss_ortho
        return self._ds






