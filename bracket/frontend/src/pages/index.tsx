import { lazy } from 'react';

import { isAdminSession } from '@services/local_storage';
import PublicHomePage from './public_home';

const AdminHomePage = lazy(() => import('./admin_home'));

// Quien no es administrador (visitantes y jugadores con cuenta) ve la portada pública; el
// organizador (ADMIN) ve su panel.
export default function HomePage() {
  return isAdminSession() ? <AdminHomePage /> : <PublicHomePage />;
}
