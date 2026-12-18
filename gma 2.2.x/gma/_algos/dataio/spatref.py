# -*- coding: utf-8 -*-

from .base import error, gdata, get_spat_ref, get_coord_transform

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
        
        if isinstance(Proj, SpatialReference):
            self._spat_ref = Proj._spat_ref# .clone()
            self._metadata = Proj._metadata
        else:
            self._spat_ref = get_spat_ref(Proj)
            self._metadata = {}

        if isinstance(Proj, str):
            try:
                USAGE = list(eval(Proj.split('BBOX[')[-1].split(']')[0]))
                self._metadata['USAGE'] = [USAGE[1], USAGE[0], USAGE[3], USAGE[2]]
            except:
                pass

    @property 
    def AeraOfUse(self):
        '''Get the area where the coordinate system is used. West, South, East, North in degree.'''    
        try:
            west, south, east, north = [float(l) for l in self._metadata.get('USAGE')]
        except:
            aou = self._spat_ref.area_of_use
            if aou is None:
                wkid = self.WKID
                if wkid[0]:
                    ncrs = get_spat_ref(int(wkid[0]))
                    aou = ncrs.area_of_use
            if aou is None:
                cen_lon = self._central_longitude
                west = cen_lon - 180
                east = cen_lon + 180          
                south = -90
                north = 90
            else:
                west, south, east, north = aou
            
        def tran_deg(deg, vmax = 180):
            if (vmax >= deg >= -vmax):
                return deg
            elif deg > vmax:
                return (deg - vmax) % (vmax * 2) - vmax
            else:
                return (deg + vmax) % (-vmax * 2) + vmax
            
        west = tran_deg(west, 180)
        east = tran_deg(east, 180)
        south = tran_deg(south, 90)
        north = tran_deg(north, 90)

        return west, south, east, north
    
    @property
    def AngularUnits(self):    
        '''Angular units.--> float'''   
        return self._spat_ref.angular_units

    @property 
    def AxesCount(self):    
        '''Number of coordinate axes.--> int'''    
        return self._spat_ref.axes_count
    
    @property
    def DatumName(self):    
        '''Datum name.--> str'''    
        return self._spat_ref.datum_name
    
    def Export(self, Format = 'Wkt'):
        '''
        Export projection to string.
        
        **Optional
        ----------
        Format = str. Default 'Wkt'.
            Export format. Can be 'MICoordSys', 'PCI', 'PROJJSON', 'PrettyWkt', 
            'Proj4', 'USGS', 'Wkt', 'XML'.        
        
        '''
        try:
            geom = self._spat_ref.export_to(Format)
        except Exception as E:
            mm = ['MICoordSys', 'PCI', 'PROJJSON', 'PrettyWkt', 'Proj4', 'USGS', 'Wkt', 'XML']

            if Format not in mm:           
                raise error.SpatRefError(errors = Format, all_sels = mm) from None
            else:
                raise error.SpatRefError(str(E)) from None
            
        return geom      
    
    def GetProjParms(self):
        '''Get projection parameters.'''
        parms = {}
        if 'projected' in self.Type:
            proj_json = self.Export('PROJJSON')
            
            try:
                parms_list = eval(proj_json)['conversion']['parameters']
            except:
                try:
                    parms_list = eval(proj_json)['components'][0]['conversion']['parameters']
                except:
                    parms_list = []
        else:
            parms_list = []
            
        for p in parms_list:
            if 'name' in p:
                name = p.pop('name')
                parms[name] = p
        return parms
    
    @property 
    def Info(self):
        '''Spatial Reference info. -> GMAHTMLTable'''
        tb = gdata.GMAHTMLTable(2, 1, 1, True)

        base_infos = {'Spatial Reference Name':self.Name, 'Aera Of Use': self.AeraOfUse, 
                      'Type': self.Type}
        wkid = self.WKID
        if wkid[0]:
            base_infos['Well-known ID'] = '%s(%s)' % tuple(wkid)

        tb.set_base_info(base_infos)
        tb.add_head(['', 'Item', 'Value', 'Type'])

        # tb.add_group_row(['Base', 'Spatial Reference Name', self.Name, ''], 3)
        # tb.add_row(['Aera Of Use', self.AeraOfUse, ''])
        # tb.add_row(['Well-known ID', *self.WKID])

        if 'projected' in self.Type.lower():
            proj_parms = self.GetProjParms()

            tb.add_group_row(['ProjCS', 'Project Method', self.ProjMethod, ''], len(proj_parms) + 2)
            tb.add_row(['Linear Unit', *self.LinearUnits])

            for k, v in proj_parms.items():

                pn = k.replace('_', ' ').title()
                u = v.get('value', '')
                un = v.get('unit', '')
                if isinstance(un, dict):
                    un = un.get('name', '')
                tb.add_row([pn, u, un])

        srs_gcs = SpatialReference(self._spat_ref.clone_gcs())

        tb.add_group_row(['GeogCS', 'Name', srs_gcs.Name, ''], 8)
        tb.add_row(['Angular Unit', *srs_gcs.AngularUnits])
        tb.add_row(['Primem', *srs_gcs.Primem])

        tb.add_row(['Datum', srs_gcs.DatumName, ''])
        tb.add_row(['Spheriod', srs_gcs.SpheroidName, ''])
        tb.add_row(['SemiMajor', srs_gcs.SemiMajor, ''])
        tb.add_row(['SemiMinor', srs_gcs.SemiMinor, ''])
        tb.add_row(['InvFlattening', srs_gcs.InvFlattening, ''])

        return tb
    
    @property 
    def InvFlattening(self):    
        '''Inverse flattening.--> float'''    
        return self._spat_ref.inv_flattening
      
    @property 
    def LinearUnits(self):    
        '''Linear units and name. -> tuple (Value, Name)'''  
        return self._spat_ref.linear_units
    
    @property
    def Name(self):    
        '''Name of the coordinate system.--> str'''    
        return self._spat_ref.name
    
    @property 
    def Primem(self):
        '''The prime meridian and name. -> tuple (Value, Name)'''  
        return self._spat_ref.primem  
    
    @property
    def ProjMethod(self):
        '''The project method name. -> str'''  
        return self._spat_ref.proj_method
      
    @property 
    def SemiMajor(self):    
        '''Semi-major axis.--> float'''    
        return self._spat_ref.semi_major
    
    @property
    def SemiMinor(self):    
        '''Semi-minor axis.--> float'''    
        return self._spat_ref.semi_minor
    
    @property
    def SpheroidName(self):    
        '''Spheroid name.--> str'''    
        return self._spat_ref.spheroid_name
    
    @property 
    def Type(self):        
        '''Space Reference Type'''
        return self._spat_ref.type
   
    @property 
    def WKID(self):    
        '''Well-known ID Code and name. -> tuple (Value, Name)'''  
        try:
            sr_id, sr_name = self._spat_ref.well_known_id
        except:
            sr_id, sr_name = '', ''
            
        return sr_id, sr_name

    def __eq__(self, spat_ref):
        '''
        Test whether the two spatial references are the same. -> bool
        '''
        if not isinstance(spat_ref, SpatialReference):
            return self.Export() == str(spat_ref)
    
        new_spat_ref = SpatialReference(spat_ref)._spat_ref
        return self._spat_ref == new_spat_ref
    
    @property
    def _central_longitude(self):
        '''Get the longitude of the central meridian.'''
        if 'projected' not in self.Type:
            cen_lon = self.Primem[0]
        else:
            cen_lon = 0
            proj_parms = self.GetProjParms()
            cen_lon_names = ['Longitude of natural origin',
                             'Longitude of projection centre',
                             'Longitude of origin',
                             'Longitude of false origin']
            
            for n in cen_lon_names:
                if n in proj_parms:
                    cen_lon = proj_parms[n]['value']
                    break

        return cen_lon  
    
    def __str__(self):  
        return f'<SpatRef:{self.Name}>'
    
    def __repr__(self):
        return f'<SpatRef:{self.Name}>'  
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.Info.to_html()
    
class CoordinateTransformation:
    
    def __init__(self, InProj, OutProj):

        self._in_srs = SpatialReference(InProj)._spat_ref
        self._tr_srs = SpatialReference(OutProj)._spat_ref
        self._tran = get_coord_transform(self._in_srs, self._tr_srs)
        
    def TransformGeometry(self, Geometry):

        self._tran.transform_geometry(Geometry)
        Geometry.set_spat_ref(self._tr_srs)
        return Geometry

    def TransformPoints(self, Points):
        tr_pt = self._tran.transform_points(Points)
        return tr_pt
    
