import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '@/components/Layout';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import { Plus, Edit, Trash2, Package, ChevronDown, ChevronUp } from 'lucide-react';
import CSVImport from '@/components/CSVImport';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Switch } from '@/components/ui/switch';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Products({ user, onLogout }) {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [formData, setFormData] = useState({
    // Basic fields
    title: '',
    description: '',
    link: '',
    image_link: '',
    price: '',
    currency: 'USD',
    availability: 'in_stock',
    inventory_quantity: '',
    enable_search: true,
    enable_checkout: true,
    brand: '',
    product_category: '',
    // Extended fields
    gtin: '',
    mpn: '',
    additional_image_links: [],
    video_link: '',
    sale_price: '',
    condition: 'new',
    material: '',
    dimensions: '',
    weight: '',
    color: '',
    size: '',
    gender: '',
    age_group: '',
    seller_name: '',
    return_window_days: ''
  });

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
    } catch (error) {
      toast.error('Failed to fetch products');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const payload = {
        ...formData,
        price: parseFloat(formData.price),
        inventory_quantity: parseInt(formData.inventory_quantity)
      };

      if (editingProduct) {
        await axios.put(`${API}/products/${editingProduct.id}`, payload);
        toast.success('Product updated successfully');
      } else {
        await axios.post(`${API}/products`, payload);
        toast.success('Product created successfully');
      }

      setIsDialogOpen(false);
      resetForm();
      fetchProducts();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Operation failed');
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (product) => {
    setEditingProduct(product);
    setFormData({
      title: product.title,
      description: product.description,
      link: product.link || '',
      image_link: product.image_link || '',
      price: product.price.toString(),
      currency: product.currency,
      availability: product.availability,
      inventory_quantity: product.inventory_quantity.toString(),
      enable_search: product.enable_search,
      enable_checkout: product.enable_checkout,
      brand: product.brand || '',
      product_category: product.product_category || '',
      gtin: product.gtin || '',
      mpn: product.mpn || '',
      additional_image_links: product.additional_image_links || [],
      video_link: product.video_link || '',
      sale_price: product.sale_price ? product.sale_price.toString() : '',
      condition: product.condition || 'new',
      material: product.material || '',
      dimensions: product.dimensions || '',
      weight: product.weight || '',
      color: product.color || '',
      size: product.size || '',
      gender: product.gender || '',
      age_group: product.age_group || '',
      seller_name: product.seller_name || '',
      return_window_days: product.return_window_days ? product.return_window_days.toString() : ''
    });
    setIsDialogOpen(true);
  };

  const handleDelete = async (productId) => {
    if (!window.confirm('Are you sure you want to delete this product?')) return;

    try {
      await axios.delete(`${API}/products/${productId}`);
      toast.success('Product deleted successfully');
      fetchProducts();
    } catch (error) {
      toast.error('Failed to delete product');
    }
  };

  const resetForm = () => {
    setFormData({
      title: '',
      description: '',
      link: '',
      image_link: '',
      price: '',
      currency: 'USD',
      availability: 'in_stock',
      inventory_quantity: '',
      enable_search: true,
      enable_checkout: true,
      brand: '',
      product_category: '',
      gtin: '',
      mpn: '',
      additional_image_links: [],
      video_link: '',
      sale_price: '',
      condition: 'new',
      material: '',
      dimensions: '',
      weight: '',
      color: '',
      size: '',
      gender: '',
      age_group: '',
      seller_name: '',
      return_window_days: ''
    });
    setEditingProduct(null);
    setShowAdvanced(false);
  };

  return (
    <Layout user={user} onLogout={onLogout}>
      <div className="space-y-6" data-testid="products-page">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">Products</h1>
            <p className="text-slate-600 mt-1">Manage your product catalog</p>
          </div>
          <div className="flex gap-2">
            <CSVImport onImportComplete={fetchProducts} />
            <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
              <DialogTrigger asChild>
                <Button onClick={resetForm} data-testid="add-product-btn">
                  <Plus className="w-4 h-4 mr-2" />
                  Add Product
                </Button>
              </DialogTrigger>
            <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>{editingProduct ? 'Edit Product' : 'Add New Product'}</DialogTitle>
                <DialogDescription>
                  Fill in the product details. Required fields marked with *
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4" data-testid="product-form">
                <Tabs defaultValue="basic" className="w-full">
                  <TabsList className="grid w-full grid-cols-3">
                    <TabsTrigger value="basic">Basic Info</TabsTrigger>
                    <TabsTrigger value="details">Details</TabsTrigger>
                    <TabsTrigger value="advanced">Advanced</TabsTrigger>
                  </TabsList>
                  
                  {/* Basic Info Tab */}
                  <TabsContent value="basic" className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="col-span-2">
                        <Label htmlFor="title">Title *</Label>
                        <Input
                          id="title"
                          value={formData.title}
                          onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                          required
                          data-testid="product-title-input"
                        />
                      </div>
                      <div className="col-span-2">
                        <Label htmlFor="description">Description *</Label>
                        <Textarea
                          id="description"
                          value={formData.description}
                          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                          required
                          rows={3}
                          data-testid="product-description-input"
                        />
                      </div>
                      <div>
                        <Label htmlFor="price">Price *</Label>
                        <Input
                          id="price"
                          type="number"
                          step="0.01"
                          value={formData.price}
                          onChange={(e) => setFormData({ ...formData, price: e.target.value })}
                          required
                          data-testid="product-price-input"
                        />
                      </div>
                      <div>
                        <Label htmlFor="currency">Currency</Label>
                        <Select value={formData.currency} onValueChange={(value) => setFormData({ ...formData, currency: value })}>
                          <SelectTrigger data-testid="product-currency-select">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="USD">USD</SelectItem>
                            <SelectItem value="EUR">EUR</SelectItem>
                            <SelectItem value="GBP">GBP</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                      <div>
                        <Label htmlFor="inventory">Inventory Quantity *</Label>
                        <Input
                          id="inventory"
                          type="number"
                          value={formData.inventory_quantity}
                          onChange={(e) => setFormData({ ...formData, inventory_quantity: e.target.value })}
                          required
                          data-testid="product-inventory-input"
                        />
                      </div>
                      <div>
                        <Label htmlFor="availability">Availability</Label>
                        <Select value={formData.availability} onValueChange={(value) => setFormData({ ...formData, availability: value })}>
                          <SelectTrigger data-testid="product-availability-select">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="in_stock">In Stock</SelectItem>
                            <SelectItem value="out_of_stock">Out of Stock</SelectItem>
                            <SelectItem value="preorder">Preorder</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                      <div className="col-span-2">
                        <Label htmlFor="link">Product Link</Label>
                        <Input
                          id="link"
                          type="url"
                          placeholder="https://..."
                          value={formData.link}
                          onChange={(e) => setFormData({ ...formData, link: e.target.value })}
                          data-testid="product-link-input"
                        />
                      </div>
                      <div className="col-span-2">
                        <Label htmlFor="image_link">Image URL</Label>
                        <Input
                          id="image_link"
                          type="url"
                          placeholder="https://..."
                          value={formData.image_link}
                          onChange={(e) => setFormData({ ...formData, image_link: e.target.value })}
                          data-testid="product-image-input"
                        />
                      </div>
                      <div className="flex items-center space-x-2 col-span-2">
                        <Switch
                          id="enable_search"
                          checked={formData.enable_search}
                          onCheckedChange={(checked) => setFormData({ ...formData, enable_search: checked })}
                        />
                        <Label htmlFor="enable_search">Enable in ChatGPT Search</Label>
                      </div>
                      <div className="flex items-center space-x-2 col-span-2">
                        <Switch
                          id="enable_checkout"
                          checked={formData.enable_checkout}
                          onCheckedChange={(checked) => setFormData({ ...formData, enable_checkout: checked })}
                        />
                        <Label htmlFor="enable_checkout">Enable Instant Checkout</Label>
                      </div>
                    </div>
                  </TabsContent>
                  
                  {/* Details Tab */}
                  <TabsContent value="details" className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="brand">Brand</Label>
                        <Input
                          id="brand"
                          value={formData.brand}
                          onChange={(e) => setFormData({ ...formData, brand: e.target.value })}
                          data-testid="product-brand-input"
                        />
                      </div>
                      <div>
                        <Label htmlFor="category">Category</Label>
                        <Input
                          id="category"
                          placeholder="e.g., SaaS > B2B"
                          value={formData.product_category}
                          onChange={(e) => setFormData({ ...formData, product_category: e.target.value })}
                          data-testid="product-category-input"
                        />
                      </div>
                      <div>
                        <Label htmlFor="gtin">GTIN</Label>
                        <Input
                          id="gtin"
                          placeholder="Global Trade Item Number"
                          value={formData.gtin}
                          onChange={(e) => setFormData({ ...formData, gtin: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="mpn">MPN</Label>
                        <Input
                          id="mpn"
                          placeholder="Manufacturer Part Number"
                          value={formData.mpn}
                          onChange={(e) => setFormData({ ...formData, mpn: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="condition">Condition</Label>
                        <Select value={formData.condition} onValueChange={(value) => setFormData({ ...formData, condition: value })}>
                          <SelectTrigger>
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="new">New</SelectItem>
                            <SelectItem value="refurbished">Refurbished</SelectItem>
                            <SelectItem value="used">Used</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                      <div>
                        <Label htmlFor="sale_price">Sale Price</Label>
                        <Input
                          id="sale_price"
                          type="number"
                          step="0.01"
                          placeholder="Optional discount price"
                          value={formData.sale_price}
                          onChange={(e) => setFormData({ ...formData, sale_price: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="material">Material</Label>
                        <Input
                          id="material"
                          placeholder="e.g., Cotton, Steel"
                          value={formData.material}
                          onChange={(e) => setFormData({ ...formData, material: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="color">Color</Label>
                        <Input
                          id="color"
                          value={formData.color}
                          onChange={(e) => setFormData({ ...formData, color: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="size">Size</Label>
                        <Input
                          id="size"
                          placeholder="S, M, L, XL"
                          value={formData.size}
                          onChange={(e) => setFormData({ ...formData, size: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="weight">Weight</Label>
                        <Input
                          id="weight"
                          placeholder="e.g., 1.5 kg"
                          value={formData.weight}
                          onChange={(e) => setFormData({ ...formData, weight: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="dimensions">Dimensions</Label>
                        <Input
                          id="dimensions"
                          placeholder="e.g., 10x20x30 cm"
                          value={formData.dimensions}
                          onChange={(e) => setFormData({ ...formData, dimensions: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="gender">Gender</Label>
                        <Select value={formData.gender} onValueChange={(value) => setFormData({ ...formData, gender: value })}>
                          <SelectTrigger>
                            <SelectValue placeholder="Select gender" />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="male">Male</SelectItem>
                            <SelectItem value="female">Female</SelectItem>
                            <SelectItem value="unisex">Unisex</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                    </div>
                  </TabsContent>
                  
                  {/* Advanced Tab */}
                  <TabsContent value="advanced" className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="col-span-2">
                        <Label htmlFor="video_link">Video URL</Label>
                        <Input
                          id="video_link"
                          type="url"
                          placeholder="https://..."
                          value={formData.video_link}
                          onChange={(e) => setFormData({ ...formData, video_link: e.target.value })}
                        />
                      </div>
                      <div>
                        <Label htmlFor="age_group">Age Group</Label>
                        <Select value={formData.age_group} onValueChange={(value) => setFormData({ ...formData, age_group: value })}>
                          <SelectTrigger>
                            <SelectValue placeholder="Select age group" />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="adult">Adult</SelectItem>
                            <SelectItem value="teen">Teen</SelectItem>
                            <SelectItem value="kids">Kids</SelectItem>
                            <SelectItem value="infant">Infant</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                      <div>
                        <Label htmlFor="return_window">Return Window (days)</Label>
                        <Input
                          id="return_window"
                          type="number"
                          placeholder="30"
                          value={formData.return_window_days}
                          onChange={(e) => setFormData({ ...formData, return_window_days: e.target.value })}
                        />
                      </div>
                      <div className="col-span-2">
                        <Label htmlFor="seller_name">Seller Name</Label>
                        <Input
                          id="seller_name"
                          value={formData.seller_name}
                          onChange={(e) => setFormData({ ...formData, seller_name: e.target.value })}
                        />
                      </div>
                    </div>
                  </TabsContent>
                </Tabs>
                
                <div className="flex gap-4 pt-4 border-t">
                  <Button type="submit" disabled={loading} data-testid="product-submit-btn">
                    {loading ? 'Saving...' : editingProduct ? 'Update' : 'Create'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => setIsDialogOpen(false)}>
                    Cancel
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {/* Products Grid */}
        {loading && products.length === 0 ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          </div>
        ) : products.length === 0 ? (
          <Card className="border-slate-200" data-testid="no-products-message">
            <CardContent className="flex flex-col items-center justify-center py-12">
              <Package className="w-16 h-16 text-slate-300 mb-4" />
              <h3 className="text-lg font-semibold text-slate-900 mb-2">No products yet</h3>
              <p className="text-slate-600 mb-4">Get started by adding your first product</p>
              <Button onClick={() => setIsDialogOpen(true)}>
                <Plus className="w-4 h-4 mr-2" />
                Add Product
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {products.map((product) => (
              <Card key={product.id} className="border-slate-200 hover:shadow-lg transition-shadow" data-testid={`product-card-${product.id}`}>
                <CardHeader>
                  {product.image_link && (
                    <img
                      src={product.image_link}
                      alt={product.title}
                      className="w-full h-48 object-cover rounded-lg mb-4"
                    />
                  )}
                  <CardTitle className="text-lg">{product.title}</CardTitle>
                  <CardDescription className="line-clamp-2">{product.description}</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-2xl font-bold text-slate-900">
                        ${product.price}
                      </span>
                      <Badge variant={product.availability === 'in_stock' ? 'default' : 'secondary'}>
                        {product.availability.replace('_', ' ')}
                      </Badge>
                    </div>
                    <div className="text-sm text-slate-600">
                      <p>Inventory: <span className="font-medium">{product.inventory_quantity} units</span></p>
                      {product.brand && <p>Brand: <span className="font-medium">{product.brand}</span></p>}
                    </div>
                    <div className="flex gap-2 pt-3">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleEdit(product)}
                        className="flex-1"
                        data-testid={`edit-product-${product.id}`}
                      >
                        <Edit className="w-4 h-4 mr-1" />
                        Edit
                      </Button>
                      <Button
                        size="sm"
                        variant="destructive"
                        onClick={() => handleDelete(product.id)}
                        data-testid={`delete-product-${product.id}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
