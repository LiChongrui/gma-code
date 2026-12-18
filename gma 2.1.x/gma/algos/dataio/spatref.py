# -*- coding: utf-8 -*-

from .base import _osr, BaseSpatialReference, pd, cached_property

class SpatialReference:
    '''
    Coordinate system!
    
    **Optional
    ----------
    Proj = str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    '''
    
    def __init__(self, Proj = 'WGS84'):
        
        self._metadata = {}
        
        def ImportFromWKID(WKID):
            try:
                WKID = int(WKID)
            except:
                return 1
            Info = _osr.SpatialReference_ImportFromEPSG(self._spat_ref, WKID)
            if Info != 0:
                Info = _osr.SpatialReference_ImportFromEPSGA(self._spat_ref, WKID)    
            return Info
        
        def ImportFromStr(Proj):
            ProjWKT = _osr.GetUserInputAsWKT(Proj)
            if isinstance(ProjWKT, str):
                Info = _osr.SpatialReference_ImportFromWkt(self._spat_ref, ProjWKT)
                return Info
                    
            ProjMethods = ['Wkt', 'Proj4', 'ESRI', 'MICoordSys', 
                           'Ozi', 'PCI', 'USGS', 'Url', 'XML']
            for M in ProjMethods:
                try:
                    Info = eval(f'_osr.SpatialReference_ImportFrom{M}(self._spat_ref, Proj)')
                except:
                    Info = 5
                    continue
                if Info == 0:
                    return 0
            return 5 
        
        def SetMetadata(Proj):
            try:  
                USAGE = list(eval(Proj.split('BBOX[')[-1].split(']')[0]))
                self._metadata['USAGE'] = [USAGE[1], USAGE[0], USAGE[3], USAGE[2]]
            except:
                pass

        if isinstance(Proj, SpatialReference):
            self._spat_ref = Proj._spat_ref  
        elif isinstance(Proj, BaseSpatialReference):
            self._spat_ref = _osr.SpatialReference_Clone(Proj)
        else:
            self._spat_ref = BaseSpatialReference()
            if Proj not in ('', None):
                Info = ImportFromWKID(Proj)
                if Info != 0:
                    Info = ImportFromStr(str(Proj))
                    SetMetadata(Proj)  
                if Info != 0:
                    raise ValueError(f'Unsupported coordinate system: {Proj}!')
    
    @property 
    def AeraOfUse(self):
        '''Get the area where the coordinate system is used. West, South, East, North in degree.'''    
        try:
            West, South, East, North = [float(l) for l in
                                        self._metadata.get('USAGE')]
        except:        
            AOU = _osr.SpatialReference_GetAreaOfUse(self._spat_ref)
            if AOU is not None:
                West = _osr.OSRAreaOfUse_west_lon_degree_get(AOU)
                East = _osr.OSRAreaOfUse_east_lon_degree_get(AOU)
                South = _osr.OSRAreaOfUse_south_lat_degree_get(AOU)
                North = _osr.OSRAreaOfUse_north_lat_degree_get(AOU)
            else:
                CLONG = self._central_longitude
                West = CLONG - 180
                East = CLONG + 180          
                South = -90
                North = 90
            
        def TranLON(BOUOne, Max = 180):
            if (Max >= BOUOne >= -Max):
                return BOUOne
            elif BOUOne > Max:
                return (BOUOne - Max) % (Max * 2) - Max
            else:
                return (BOUOne + Max) % (-Max * 2) + Max

        West = TranLON(West, 180)
        East = TranLON(East, 180)
        South = TranLON(South, 90)
        North = TranLON(North, 90)

        return [West, South, East, North]
    
    @property
    def AngularUnits(self):    
        '''Angular units.--> float'''   
        
        Value = _osr.SpatialReference_GetAngularUnits(self._spat_ref)
        Units = _osr.SpatialReference_GetAngularUnitsName(self._spat_ref)
        
        return [Value, Units]
    
    @property 
    def AxesCount(self):    
        '''Number of coordinate axes.--> int'''    
        return _osr.SpatialReference_GetAxesCount(self._spat_ref)
    
    
    @property
    def DatumName(self):    
        '''Datum name.--> str'''    
        return _osr.SpatialReference_GetAttrValue(self._spat_ref, "DATUM")    
    
    def Export(self, Format = 'Wkt'):
        '''
        Export projection to string.
        
        **Optional
        ----------
        Format = str. Default 'Wkt'.
            Export format. Can be 'MICoordSys', 'PCI', 'PROJJSON', 'PrettyWkt', 
            'Proj4', 'USGS', 'Wkt', 'XML'.        
        
        '''
        MM = ['MICoordSys', 'PCI', 'PROJJSON', 'PrettyWkt', 'Proj4', 'USGS', 'Wkt', 'XML']
        try:
            Geom = eval(f'_osr.SpatialReference_ExportTo{Format}(self._spat_ref)')
        except:
            if Format not in MM:           
                raise ValueError(f'Please select the type from {", ".join(MM)}!') from None
            else:
                return ''
        return Geom      
    
    def GetProjParms(self):
        '''Get projection parameters.'''
        Parms = {}
        if _osr.SpatialReference_IsProjected(self._spat_ref) == 1:
            PROJJSON = _osr.SpatialReference_ExportToPROJJSON(self._spat_ref)
            try:
                ParmsList = eval(PROJJSON)['conversion']['parameters']
            except:
                try:
                    ParmsList = eval(PROJJSON)['components'][0]['conversion']['parameters']
                except:
                    ParmsList = []
        else:
            ParmsList = []
            
        for p in ParmsList:
            if 'name' in p:
                Name = p.pop('name')
                Parms[Name] = p
        return Parms

    @cached_property  
    def Info(self):
        '''Spatial Reference info. -> DataFrame'''
        if self.__str__() == '':
            return pd.DataFrame()

        SpatRefInfo = self._spat_info

        GeogCSInfo = self._geog_info
        
        ProjCSInfo = self._proj_info

        ########################################################

        return pd.concat([SpatRefInfo, ProjCSInfo, GeogCSInfo])
    
    @property 
    def InvFlattening(self):    
        '''Inverse flattening.--> float'''    
        return _osr.SpatialReference_GetInvFlattening(self._spat_ref)
      
    @property 
    def LinearUnits(self):    
        '''Linear units and name. -> list [Value, Name]'''  
        
        Value = _osr.SpatialReference_GetLinearUnits(self._spat_ref)
        Units = _osr.SpatialReference_GetLinearUnitsName(self._spat_ref)
        
        return [Value, Units]    
    
    @property
    def Name(self):    
        '''Name of the coordinate system.--> str'''    
        return _osr.SpatialReference_GetName(self._spat_ref)
    
    @property 
    def Primem(self):
        '''The prime meridian and name. -> list [Value, Name]'''  
        
        Value = _osr.SpatialReference_GetAttrValue(self._spat_ref, 'PRIMEM', 1)
        Value = 0 if Value is None else float(Value)
        
        Name = _osr.SpatialReference_GetAttrValue(self._spat_ref, 'PRIMEM', 0)
        
        return [Value, Name]     
    
    @property
    def ProjMethod(self):
        '''The project method name. -> str'''  
        return _osr.SpatialReference_GetAttrValue(self._spat_ref, 'PROJECTION')  
    
    # def SaveAs(self, Output, Format = 'ArcGIS'):
    #     '''
    #     Save DataSet as a raster file.

    #     Parameters
    #     ----------
    #     Output: str.
    #         The output spatial reference file path.
            
    #     **Optional
    #     ----------
    #     Format = str. Default 'ArcGIS'.
    #         Output file format. Supported formats include: 
                
    #             'ArcGIS', 'GMA', 'Proj4'.

    #     '''
        
    #     SupFormats = ['ArcGIS', 'GMA', 'Proj4']
    #     if Format not in SupFormats:
    #         raise ValueError(f'Unsupported formats {Format}, '
    #                          'please select one from {", ".join(SupFormats)}!')
        
    #     if Format == 'Proj4':
    #         Proj = self.Spat.Export('Proj4')
    #     elif Format == 'GMA':
    #         Proj = str({'WKT':self.Spat.Export(), 
    #                     'Metadata': self.Spat._metadata})
    #     else:
    #         Proj = self.Spat.Export()  
    #     with open(Output, 'w') as f:
    #         f.write(Proj)
      
    @property 
    def SemiMajor(self):    
        '''Semi-major axis.--> float'''    
        return _osr.SpatialReference_GetSemiMajor(self._spat_ref)
    
    @property
    def SemiMinor(self):    
        '''Semi-minor axis.--> float'''    
        return _osr.SpatialReference_GetSemiMinor(self._spat_ref)
    
    @property
    def SpheroidName(self):    
        '''Spheroid name.--> str'''    
        return _osr.SpatialReference_GetAttrValue(self._spat_ref, "SPHEROID")
    
    @property 
    def Type(self):        
        '''Space Reference Type'''
        Type = []
        if _osr.SpatialReference_IsCompound(self._spat_ref) == 1:
            Type.append('Compound')
        if _osr.SpatialReference_IsDerivedGeographic(self._spat_ref) == 1:
            Type.append('DerivedGeographic')
        if _osr.SpatialReference_IsGeocentric(self._spat_ref) == 1:
            Type.append('Geocentric')
        if _osr.SpatialReference_IsGeographic(self._spat_ref) == 1:
            Type.append('Geographic')
        if _osr.SpatialReference_IsLocal(self._spat_ref) == 1:
            Type.append('Local')
        if _osr.SpatialReference_IsProjected(self._spat_ref) == 1:
            Type.append('Projected')
        if _osr.SpatialReference_IsVertical(self._spat_ref) == 1:
            Type.append('Vertical')
            
        Type = '/'.join(Type)
        
        return Type
   
    @property 
    def WKID(self):    
        '''Well-known ID Code and name. -> list [Value, Name]'''  
        
        try:
            if _osr.SpatialReference_AutoIdentifyEPSG(self._spat_ref) == 0:
                ID = int(_osr.SpatialReference_GetAttrValue(self._spat_ref, 'AUTHORITY', 1))
                IDName = _osr.SpatialReference_GetAttrValue(self._spat_ref, 'AUTHORITY', 0)  
            else:
                ID = IDName = ''
        except:
            ID = IDName = ''
            
        return [ID, IDName]

    def __eq__(self, OSpatRef):
        '''
        Test whether the two spatial references are the same. -> bool
        '''    
        OSpatRef = SpatialReference(OSpatRef)
                              
        if _osr.SpatialReference_IsSame(self._spat_ref, OSpatRef._spat_ref) == 1:
            return True
        elif self.Export() == OSpatRef.Export():
            return True
        else:
            return False

    @cached_property 
    def _geog_info(self):
        '''Geographic info. -> DataFrame'''

        GeogCS = SpatialReference(_osr.SpatialReference_CloneGeogCS(self._spat_ref))
        
        
        Indexs0 = ['GeogCS'] * 8
        Indexs1 = ['Name', 'Angular Unit', 'Primem', 'Datum', 'Spheriod', 'SemiMajor',
                    'SemiMinor', 'InvFlattening']
        Index = pd.MultiIndex.from_arrays([Indexs0, Indexs1])
        
        GeogCSInfo = pd.DataFrame('', index = Index,
                                  columns = ['Value', 'Type'], 
                                  dtype = 'object')
        GeogCSInfo.columns.name = 'Item'    

        GeogCSInfo.at[('GeogCS', 'Name'), 'Value'] = GeogCS.Name
        
        GeogCSInfo.loc[('GeogCS', 'Angular Unit'), :] = GeogCS.AngularUnits
        
        GeogCSInfo.loc[('GeogCS', 'Primem'), :] = GeogCS.Primem
        
        GeogCSInfo.at[('GeogCS', 'Datum'), 'Value'] = GeogCS.DatumName
        
        GeogCSInfo.at[('GeogCS', 'Spheriod'), 'Value'] = GeogCS.SpheroidName
        GeogCSInfo.at[('GeogCS', 'SemiMajor'), 'Value'] = GeogCS.SemiMajor
        GeogCSInfo.at[('GeogCS', 'SemiMinor'), 'Value'] = GeogCS.SemiMinor
        
        GeogCSInfo.at[('GeogCS', 'InvFlattening'), 'Value'] = GeogCS.InvFlattening

        return GeogCSInfo  
    
    @cached_property
    def _central_longitude(self):
        '''Get the longitude of the central meridian.'''
        if _osr.SpatialReference_IsProjected(self._spat_ref) == 0:
            CLONG = self.Primem[0]
        else:
            CLONG = 0
            ProjParms = self.GetProjParms()
            CLONGNames = ['Longitude of natural origin',
                          'Longitude of projection centre',
                          'Longitude of origin',
                          'Longitude of false origin']
            
            for n in CLONGNames:
                if n in ProjParms:
                    CLONG = ProjParms[n]['value']
                    break

        return CLONG

    @cached_property 
    def _proj_info(self):
        '''Projected info. -> DataFrame.'''
        
        if 'Projected' in self.Type:
            
            Indexs1 = ['Projection Method']
            Values = [self.ProjMethod]
            Units = ['']
            
            Indexs1.append('Linear Unit')
            
            LinearUnits = self.LinearUnits
            Values.append(LinearUnits[0])
            Units.append(LinearUnits[1])

            ProjParms = self.GetProjParms()
            
            for k, v in ProjParms.items():
                PN = k.replace('_', ' ').title()
                Indexs1.append(PN)
                Values.append(v.get('value', ''))

                U = v.get('unit', '')
                if isinstance(U, dict):
                    Units.append(U.get('value', ''))
                else:
                    Units.append(U)

            Indexs0 = ['ProjCS'] * len(Indexs1)
            Index = pd.MultiIndex.from_arrays([Indexs0, Indexs1])
            
            ProjCSInfo = pd.DataFrame('', index = Index,
                                      columns = ['Value', 'Type'], 
                                      dtype = 'object')
            ProjCSInfo.columns.name = 'Item'            

            ProjCSInfo['Value'] = Values
            ProjCSInfo['Type'] = Units
            
        else:
            ProjCSInfo = pd.DataFrame()
        
        return ProjCSInfo  

    @cached_property 
    def _spat_info(self):
        '''Spatial Reference info. -> DataFrame'''
        
        Indexs0 = ['Base'] * 3
        Indexs1 = ['Spatial Reference Name', 'Aera Of Use', 'Well-known ID']
        Index = pd.MultiIndex.from_arrays([Indexs0, Indexs1])
        
        SpatRefInfo = pd.DataFrame('', index = Index, 
                                    columns = ['Value', 'Type'], dtype = 'object')
        SpatRefInfo.columns.name = 'Item'
        
        SpatRefInfo.loc[Index[0], 'Value'] = self.Name
        SpatRefInfo.loc[Index[1], 'Value'] = self.AeraOfUse
        
        SpatRefInfo.loc[Index[2], :] = self.WKID

        return SpatRefInfo         
    
    def __str__(self):  
        return f'<SpatRef:{self.Name}>'
    
    def __repr__(self):
        return f'<SpatRef:{self.Name}>'  
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''

        return self.Info._repr_html_()
    
class CoordinateTransformation:
    
    def __init__(self, InProj, OutProj):
        
        InSpat = SpatialReference(InProj)._spat_ref
        OutSpat = SpatialReference(OutProj)._spat_ref
        
        _osr.SpatialReference_SetAxisMappingStrategy(InSpat, 0)
        _osr.SpatialReference_SetAxisMappingStrategy(OutSpat, 0)
        
        self.Tran = _osr.CreateCoordinateTransformation(InSpat, OutSpat) 
        
        self.out_spat = OutSpat
        
    def GeometryTransform(self, geom):
        
        tran_res = geom.transform(self.Tran)
        geom.set_spat_ref(self.out_spat)
        
        return tran_res
    
    def TransformPoints(self, Points):

        return self.Tran.TransformPoints(Points)
    
    
# def CreateCoordinateTransformation(InProj, OutProj):
    
#     InSpat = SpatialReference(InProj)
#     OutSpat = SpatialReference(OutProj)
    
#     _osr.SpatialReference_SetAxisMappingStrategy(InSpat._spat_ref, 0)
#     _osr.SpatialReference_SetAxisMappingStrategy(OutSpat._spat_ref, 0)

#     Tran = _osr.CreateCoordinateTransformation(InSpat._spat_ref, 
#                                                OutSpat._spat_ref)  
    
#     return Tran
    
